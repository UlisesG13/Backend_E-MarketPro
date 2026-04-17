import uuid
import math
from decimal import Decimal
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from infra.repositories.order_repository import OrderRepository, CustomerRepository
from infra.repositories.product_repository import ProductRepository
from infra.repositories.store_repository import StoreRepository
from domain.exceptions import NotFoundError, ForbiddenError
from schemas.order_schemas import CustomerAddressCreate


class OrderUseCase:
    def __init__(self, db: AsyncSession):
        self.order_repo = OrderRepository(db)
        self.product_repo = ProductRepository(db)
        self.store_repo = StoreRepository(db)
        self.customer_repo = CustomerRepository(db)
        self.db = db

    async def list_admin_orders(self, store_id: uuid.UUID, page: int, limit: int, **filters) -> dict:
        orders, total = await self.order_repo.list_by_store(store_id, page=page, limit=limit, **filters)
        return {"items": orders, "total": total, "page": page, "limit": limit, "pages": math.ceil(total / limit) if limit else 1}

    async def get_admin_order(self, store_id: uuid.UUID, order_id: uuid.UUID):
        order = await self.order_repo.get_by_id(order_id, store_id)
        if not order:
            raise NotFoundError("Order not found")
        return order

    async def update_order_status(self, store_id: uuid.UUID, order_id: uuid.UUID, status: str):
        order = await self.order_repo.get_by_id(order_id, store_id)
        if not order:
            raise NotFoundError("Order not found")
        updated = await self.order_repo.update_status(order, status)
        await self.db.commit()
        return updated

    async def get_monthly_stats(self, store_id: uuid.UUID) -> dict:
        now = datetime.utcnow()
        stats = await self.order_repo.get_monthly_stats(store_id, now.year, now.month)
        total_revenue = Decimal(str(stats["total_revenue"]))
        total_orders = stats["total_orders"]
        avg_ticket = total_revenue / total_orders if total_orders else Decimal("0")
        return {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "avg_ticket": avg_ticket,
            "month": now.strftime("%Y-%m"),
        }

    async def checkout(
        self,
        store_id: uuid.UUID,
        customer_id: uuid.UUID | None,
        customer_email: str,
        customer_name: str,
        items_request: list,
        shipping_address: dict,
        notes: str | None,
    ) -> dict:
        store = await self.store_repo.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store not found")

        plan = store.plan
        subtotal = Decimal("0")
        items_data = []

        for item_req in items_request:
            product = await self.product_repo.get_by_id_public(item_req.product_id)
            if not product or product.store_id != store_id:
                raise NotFoundError(f"Product {item_req.product_id} not found")
            if product.stock < item_req.quantity:
                raise ForbiddenError(f"Insufficient stock for {product.name}")

            line_subtotal = product.price * item_req.quantity
            subtotal += line_subtotal
            items_data.append({
                "product_id": product.id,
                "product_name": product.name,
                "product_image": product.images[0] if product.images else None,
                "unit_price": product.price,
                "quantity": item_req.quantity,
                "subtotal": line_subtotal,
            })

        commission = (subtotal * plan.payment_commission_percent / 100) + plan.payment_commission_fixed
        total = subtotal

        order = await self.order_repo.create(
            store_id=store_id,
            customer_id=customer_id,
            customer_email=customer_email,
            customer_name=customer_name,
            subtotal=subtotal,
            commission=commission,
            total=total,
            shipping_address=shipping_address,
            notes=notes,
            items_data=items_data,
        )
        await self.db.commit()
        return {"order": order, "checkout_url": None}

    async def list_customer_orders(self, customer_id: uuid.UUID, page: int, limit: int) -> dict:
        orders, total = await self.order_repo.list_by_customer(customer_id, page=page, limit=limit)
        return {"items": orders, "total": total, "page": page, "limit": limit, "pages": math.ceil(total / limit) if limit else 1}

    async def get_customer_order(self, customer_id: uuid.UUID, order_id: uuid.UUID):
        order = await self.order_repo.get_by_id_for_customer(order_id, customer_id)
        if not order:
            raise NotFoundError("Order not found")
        return order


class CustomerProfileUseCase:
    def __init__(self, db: AsyncSession):
        self.customer_repo = CustomerRepository(db)
        self.db = db

    async def get_profile(self, customer_id: uuid.UUID):
        customer = await self.customer_repo.get_by_id(customer_id)
        if not customer:
            raise NotFoundError("Customer not found")
        return customer

    async def update_profile(self, customer_id: uuid.UUID, data: dict):
        customer = await self.customer_repo.get_by_id(customer_id)
        if not customer:
            raise NotFoundError("Customer not found")
        for k, v in data.items():
            if v is not None:
                setattr(customer, k, v)
        await self.db.commit()
        return customer

    async def get_addresses(self, customer_id: uuid.UUID):
        return await self.customer_repo.get_addresses(customer_id)

    async def add_address(self, customer_id: uuid.UUID, data: CustomerAddressCreate):
        addr = await self.customer_repo.add_address(customer_id, data.model_dump())
        await self.db.commit()
        return addr

    async def update_address(self, customer_id: uuid.UUID, address_id: uuid.UUID, data: dict):
        addr = await self.customer_repo.get_address_by_id(address_id, customer_id)
        if not addr:
            raise NotFoundError("Address not found")
        updated = await self.customer_repo.update_address(addr, {k: v for k, v in data.items() if v is not None})
        await self.db.commit()
        return updated

    async def delete_address(self, customer_id: uuid.UUID, address_id: uuid.UUID):
        addr = await self.customer_repo.get_address_by_id(address_id, customer_id)
        if not addr:
            raise NotFoundError("Address not found")
        await self.customer_repo.delete_address(addr)
        await self.db.commit()
