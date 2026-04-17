import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from domain.models import Product
import math


class ProductRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, product_id: uuid.UUID, store_id: uuid.UUID) -> Product | None:
        result = await self.db.execute(
            select(Product).where(
                Product.id == product_id,
                Product.store_id == store_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id_public(self, product_id: uuid.UUID) -> Product | None:
        result = await self.db.execute(
            select(Product).where(Product.id == product_id, Product.status == "active")
        )
        return result.scalar_one_or_none()

    async def list_by_store(
        self,
        store_id: uuid.UUID,
        page: int = 1,
        limit: int = 20,
        status: str | None = None,
        category: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Product], int]:
        query = select(Product).where(Product.store_id == store_id)
        if status:
            query = query.where(Product.status == status)
        if category:
            query = query.where(Product.category == category)
        if search:
            query = query.where(Product.name.ilike(f"%{search}%"))

        count_q = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_q)
        total = total_result.scalar() or 0

        query = query.offset((page - 1) * limit).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def list_public(
        self,
        store_id: uuid.UUID,
        page: int = 1,
        limit: int = 20,
        search: str | None = None,
        category: str | None = None,
    ) -> tuple[list[Product], int]:
        query = select(Product).where(
            Product.store_id == store_id,
            Product.status == "active",
        )
        if search:
            query = query.where(
                or_(
                    Product.name.ilike(f"%{search}%"),
                    Product.category.ilike(f"%{search}%"),
                )
            )
        if category:
            query = query.where(Product.category == category)

        count_q = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_q)).scalar() or 0
        query = query.offset((page - 1) * limit).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def count_active(self, store_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.count()).where(
                Product.store_id == store_id,
                Product.status == "active",
            )
        )
        return result.scalar() or 0

    async def create(self, store_id: uuid.UUID, data: dict) -> Product:
        product = Product(store_id=store_id, **data)
        self.db.add(product)
        await self.db.flush()
        await self.db.refresh(product)
        return product

    async def update(self, product: Product, data: dict) -> Product:
        for key, value in data.items():
            if value is not None:
                setattr(product, key, value)
        await self.db.flush()
        await self.db.refresh(product)
        return product

    async def soft_delete(self, product: Product) -> Product:
        product.status = "archived"
        await self.db.flush()
        return product
