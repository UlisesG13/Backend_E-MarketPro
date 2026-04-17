import uuid
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract, text
from domain.models import Order, OrderItem, Product


class AnalyticsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def daily_sales_last_n_days(self, store_id: uuid.UUID, days: int = 7) -> list[dict]:
        result = await self.db.execute(
            select(
                func.date(Order.created_at).label("date"),
                func.coalesce(func.sum(Order.total), 0).label("revenue"),
                func.count(Order.id).label("orders"),
            )
            .where(
                Order.store_id == store_id,
                Order.payment_status == "paid",
                Order.created_at >= text(f"NOW() - INTERVAL '{days} days'"),
            )
            .group_by(func.date(Order.created_at))
            .order_by(func.date(Order.created_at))
        )
        return [{"date": str(row.date), "revenue": row.revenue, "orders": row.orders} for row in result]

    async def top_products(self, store_id: uuid.UUID, limit: int = 5) -> list[dict]:
        result = await self.db.execute(
            select(
                OrderItem.product_id,
                OrderItem.product_name,
                func.sum(OrderItem.quantity).label("total_sold"),
                func.sum(OrderItem.subtotal).label("total_revenue"),
            )
            .join(Order, Order.id == OrderItem.order_id)
            .where(Order.store_id == store_id, Order.payment_status == "paid")
            .group_by(OrderItem.product_id, OrderItem.product_name)
            .order_by(func.sum(OrderItem.subtotal).desc())
            .limit(limit)
        )
        return [
            {
                "product_id": str(row.product_id),
                "product_name": row.product_name,
                "total_sold": row.total_sold,
                "total_revenue": row.total_revenue,
            }
            for row in result
        ]

    async def monthly_totals(self, store_id: uuid.UUID, year: int, month: int) -> dict:
        result = await self.db.execute(
            select(
                func.coalesce(func.sum(Order.total), 0).label("revenue"),
                func.count(Order.id).label("orders"),
                func.coalesce(func.sum(Order.platform_commission), 0).label("commissions"),
            ).where(
                Order.store_id == store_id,
                Order.payment_status == "paid",
                extract("year", Order.created_at) == year,
                extract("month", Order.created_at) == month,
            )
        )
        row = result.one()
        return {"revenue": row.revenue, "orders": row.orders, "commissions": row.commissions}

    async def sales_by_category(self, store_id: uuid.UUID, date_from: datetime, date_to: datetime) -> list[dict]:
        result = await self.db.execute(
            select(
                Product.category,
                func.sum(OrderItem.subtotal).label("revenue"),
                func.count(Order.id.distinct()).label("orders"),
            )
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(
                Order.store_id == store_id,
                Order.payment_status == "paid",
                Order.created_at >= date_from,
                Order.created_at <= date_to,
            )
            .group_by(Product.category)
        )
        return [
            {"category": row.category or "Sin categoría", "revenue": row.revenue, "orders": row.orders}
            for row in result
        ]

    async def orders_by_status(self, store_id: uuid.UUID) -> list[dict]:
        result = await self.db.execute(
            select(Order.status, func.count(Order.id).label("count"))
            .where(Order.store_id == store_id)
            .group_by(Order.status)
        )
        rows = result.all()
        total = sum(r.count for r in rows)
        return [
            {
                "status": row.status,
                "count": row.count,
                "percentage": round(row.count / total * 100, 2) if total else 0,
            }
            for row in rows
        ]

    async def daily_evolution(self, store_id: uuid.UUID, date_from: datetime, date_to: datetime) -> list[dict]:
        result = await self.db.execute(
            select(
                func.date(Order.created_at).label("date"),
                func.coalesce(func.sum(Order.total), 0).label("revenue"),
                func.count(Order.id).label("orders"),
            )
            .where(
                Order.store_id == store_id,
                Order.payment_status == "paid",
                Order.created_at >= date_from,
                Order.created_at <= date_to,
            )
            .group_by(func.date(Order.created_at))
            .order_by(func.date(Order.created_at))
        )
        return [{"date": str(row.date), "revenue": row.revenue, "orders": row.orders} for row in result]
