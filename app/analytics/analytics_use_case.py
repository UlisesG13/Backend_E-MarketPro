import uuid
from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from infra.repositories.analytics_repository import AnalyticsRepository
from infra.repositories.store_repository import StoreRepository
from domain.exceptions import NotFoundError, FeatureNotAvailableError


class AnalyticsUseCase:
    def __init__(self, db: AsyncSession):
        self.analytics_repo = AnalyticsRepository(db)
        self.store_repo = StoreRepository(db)
        self.db = db

    async def _require_store(self, store_id: uuid.UUID):
        store = await self.store_repo.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store not found")
        return store

    async def _require_advanced_analytics(self, store_id: uuid.UUID) -> None:
        store = await self._require_store(store_id)
        if not store.plan.has_advanced_analytics:
            raise FeatureNotAvailableError("Advanced analytics requires Pro or Enterprise plan")

    async def get_dashboard(self, store_id: uuid.UUID) -> dict:
        await self._require_store(store_id)  # all plans get basic dashboard
        now = datetime.utcnow()

        daily = await self.analytics_repo.daily_sales_last_n_days(store_id, 7)
        top = await self.analytics_repo.top_products(store_id, 5)
        monthly = await self.analytics_repo.monthly_totals(store_id, now.year, now.month)

        return {
            "sales_last_7_days": daily,
            "top_5_products": top,
            "total_revenue_month": Decimal(str(monthly["revenue"])),
            "total_orders_month": monthly["orders"],
        }

    async def get_financial(self, store_id: uuid.UUID, date_from: datetime, date_to: datetime) -> dict:
        await self._require_advanced_analytics(store_id)

        by_category = await self.analytics_repo.sales_by_category(store_id, date_from, date_to)
        daily = await self.analytics_repo.daily_evolution(store_id, date_from, date_to)

        total_revenue = sum(Decimal(str(c["revenue"])) for c in by_category)
        total_commissions = Decimal("0")

        return {
            "total_revenue": total_revenue,
            "total_commissions": total_commissions,
            "net_revenue": total_revenue - total_commissions,
            "sales_by_category": by_category,
            "daily_evolution": daily,
        }

    async def get_orders_by_status(self, store_id: uuid.UUID) -> dict:
        await self._require_advanced_analytics(store_id)
        distribution = await self.analytics_repo.orders_by_status(store_id)
        total = sum(d["count"] for d in distribution)
        return {"distribution": distribution, "total": total}
