import uuid
from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from domain.models import Order, OrderItem, Customer, CustomerAddress, RefreshToken
from core.security import hash_token


class OrderRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, order_id: uuid.UUID, store_id: uuid.UUID) -> Order | None:
        result = await self.db.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == order_id, Order.store_id == store_id)
        )
        return result.scalar_one_or_none()

    async def get_by_id_for_customer(self, order_id: uuid.UUID, customer_id: uuid.UUID) -> Order | None:
        result = await self.db.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == order_id, Order.customer_id == customer_id)
        )
        return result.scalar_one_or_none()

    async def list_by_store(
        self,
        store_id: uuid.UUID,
        page: int = 1,
        limit: int = 20,
        status: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        search: str | None = None,
    ) -> tuple[list[Order], int]:
        query = select(Order).options(selectinload(Order.items)).where(Order.store_id == store_id)
        if status:
            query = query.where(Order.status == status)
        if date_from:
            query = query.where(Order.created_at >= date_from)
        if date_to:
            query = query.where(Order.created_at <= date_to)
        if search:
            query = query.where(Order.customer_email.ilike(f"%{search}%"))

        count_q = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_q)).scalar() or 0
        query = query.order_by(Order.created_at.desc()).offset((page - 1) * limit).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def list_by_customer(
        self,
        customer_id: uuid.UUID,
        page: int = 1,
        limit: int = 20,
    ) -> tuple[list[Order], int]:
        query = select(Order).options(selectinload(Order.items)).where(Order.customer_id == customer_id)
        count_q = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_q)).scalar() or 0
        query = query.order_by(Order.created_at.desc()).offset((page - 1) * limit).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def create(
        self,
        store_id: uuid.UUID,
        customer_id: uuid.UUID | None,
        customer_email: str,
        customer_name: str,
        subtotal: Decimal,
        commission: Decimal,
        total: Decimal,
        shipping_address: dict,
        notes: str | None,
        items_data: list[dict],
    ) -> Order:
        order = Order(
            store_id=store_id,
            customer_id=customer_id,
            customer_email=customer_email,
            customer_name=customer_name,
            subtotal=subtotal,
            platform_commission=commission,
            total=total,
            shipping_address=shipping_address,
            notes=notes,
        )
        self.db.add(order)
        await self.db.flush()

        for item_data in items_data:
            item = OrderItem(order_id=order.id, **item_data)
            self.db.add(item)
        await self.db.flush()
        await self.db.refresh(order)
        return order

    async def update_status(self, order: Order, status: str) -> Order:
        order.status = status
        await self.db.flush()
        return order

    async def get_monthly_stats(self, store_id: uuid.UUID, year: int, month: int) -> dict:
        from sqlalchemy import extract
        result = await self.db.execute(
            select(
                func.coalesce(func.sum(Order.total), 0).label("total_revenue"),
                func.count(Order.id).label("total_orders"),
            ).where(
                Order.store_id == store_id,
                Order.payment_status == "paid",
                extract("year", Order.created_at) == year,
                extract("month", Order.created_at) == month,
            )
        )
        row = result.one()
        return {"total_revenue": row.total_revenue, "total_orders": row.total_orders}


class CustomerRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str) -> Customer | None:
        result = await self.db.execute(select(Customer).where(Customer.email == email))
        return result.scalar_one_or_none()

    async def get_by_id(self, customer_id: uuid.UUID) -> Customer | None:
        result = await self.db.execute(select(Customer).where(Customer.id == customer_id))
        return result.scalar_one_or_none()

    async def create(self, email: str, hashed_password: str, name: str) -> Customer:
        customer = Customer(email=email, hashed_password=hashed_password, name=name)
        self.db.add(customer)
        await self.db.flush()
        await self.db.refresh(customer)
        return customer

    async def get_addresses(self, customer_id: uuid.UUID) -> list[CustomerAddress]:
        result = await self.db.execute(
            select(CustomerAddress).where(CustomerAddress.customer_id == customer_id)
        )
        return list(result.scalars().all())

    async def get_address_by_id(self, address_id: uuid.UUID, customer_id: uuid.UUID) -> CustomerAddress | None:
        result = await self.db.execute(
            select(CustomerAddress).where(
                CustomerAddress.id == address_id,
                CustomerAddress.customer_id == customer_id,
            )
        )
        return result.scalar_one_or_none()

    async def add_address(self, customer_id: uuid.UUID, data: dict) -> CustomerAddress:
        addr = CustomerAddress(customer_id=customer_id, **data)
        self.db.add(addr)
        await self.db.flush()
        await self.db.refresh(addr)
        return addr

    async def update_address(self, address: CustomerAddress, data: dict) -> CustomerAddress:
        for key, value in data.items():
            setattr(address, key, value)
        await self.db.flush()
        return address

    async def delete_address(self, address: CustomerAddress) -> None:
        await self.db.delete(address)
        await self.db.flush()

    async def save_refresh_token(self, customer_id: uuid.UUID, token: str, expires_at: datetime) -> None:
        rt = RefreshToken(
            customer_id=customer_id,
            token_hash=hash_token(token),
            expires_at=expires_at,
        )
        self.db.add(rt)
        await self.db.flush()

    async def get_refresh_token(self, token: str) -> RefreshToken | None:
        result = await self.db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == hash_token(token))
        )
        return result.scalar_one_or_none()

    async def revoke_refresh_token(self, token: str) -> None:
        rt = await self.get_refresh_token(token)
        if rt:
            rt.is_revoked = True
            await self.db.flush()
