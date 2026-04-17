import uuid
import csv
import io
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from infra.repositories.product_repository import ProductRepository
from infra.repositories.store_repository import StoreRepository
from domain.exceptions import NotFoundError, PlanLimitExceededError, FeatureNotAvailableError


BASIC_PLAN_PRODUCT_LIMIT = 100


class ProductUseCase:
    def __init__(self, db: AsyncSession):
        self.product_repo = ProductRepository(db)
        self.store_repo = StoreRepository(db)
        self.db = db

    async def list_products(self, store_id: uuid.UUID, **kwargs) -> dict:
        import math
        products, total = await self.product_repo.list_by_store(store_id, **kwargs)
        page = kwargs.get("page", 1)
        limit = kwargs.get("limit", 20)
        return {
            "items": products,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": math.ceil(total / limit) if limit else 1,
        }

    async def get_product(self, store_id: uuid.UUID, product_id: uuid.UUID):
        product = await self.product_repo.get_by_id(product_id, store_id)
        if not product:
            raise NotFoundError("Product not found")
        return product

    async def create_product(self, store_id: uuid.UUID, data: dict):
        store = await self.store_repo.get_by_id(store_id)
        if not store:
            raise NotFoundError("Store not found")

        if store.plan_id == "basic":
            active_count = await self.product_repo.count_active(store_id)
            if active_count >= BASIC_PLAN_PRODUCT_LIMIT:
                raise PlanLimitExceededError(
                    f"Basic plan allows a maximum of {BASIC_PLAN_PRODUCT_LIMIT} active products"
                )

        product = await self.product_repo.create(store_id, data)
        await self.db.commit()
        return product

    async def update_product(self, store_id: uuid.UUID, product_id: uuid.UUID, data: dict):
        product = await self.product_repo.get_by_id(product_id, store_id)
        if not product:
            raise NotFoundError("Product not found")
        updated = await self.product_repo.update(product, {k: v for k, v in data.items() if v is not None})
        await self.db.commit()
        return updated

    async def update_status(self, store_id: uuid.UUID, product_id: uuid.UUID, status: str):
        product = await self.product_repo.get_by_id(product_id, store_id)
        if not product:
            raise NotFoundError("Product not found")
        product.status = status
        await self.db.commit()
        return product

    async def delete_product(self, store_id: uuid.UUID, product_id: uuid.UUID):
        product = await self.product_repo.get_by_id(product_id, store_id)
        if not product:
            raise NotFoundError("Product not found")
        await self.product_repo.soft_delete(product)
        await self.db.commit()

    async def count_active(self, store_id: uuid.UUID) -> int:
        return await self.product_repo.count_active(store_id)

    async def export_csv(self, store_id: uuid.UUID, plan_id: str) -> str:
        store = await self.store_repo.get_by_id(store_id)
        if not store or not store.plan.has_csv_import_export:
            raise FeatureNotAvailableError("CSV export requires Enterprise plan")

        products, _ = await self.product_repo.list_by_store(store_id, page=1, limit=10000)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id", "name", "description", "price", "compare_price", "sku", "stock", "category", "status"])
        for p in products:
            writer.writerow([p.id, p.name, p.description, p.price, p.compare_price, p.sku, p.stock, p.category, p.status])
        return output.getvalue()

    async def import_csv(self, store_id: uuid.UUID, csv_content: str) -> int:
        store = await self.store_repo.get_by_id(store_id)
        if not store or not store.plan.has_csv_import_export:
            raise FeatureNotAvailableError("CSV import requires Enterprise plan")

        reader = csv.DictReader(io.StringIO(csv_content))
        count = 0
        for row in reader:
            await self.product_repo.create(store_id, {
                "name": row.get("name", ""),
                "description": row.get("description"),
                "price": Decimal(row.get("price", "0")),
                "stock": int(row.get("stock", 0)),
                "category": row.get("category"),
                "status": row.get("status", "draft"),
            })
            count += 1
        await self.db.commit()
        return count

    async def list_public(self, store_id: uuid.UUID, **kwargs) -> dict:
        import math
        products, total = await self.product_repo.list_public(store_id, **kwargs)
        page = kwargs.get("page", 1)
        limit = kwargs.get("limit", 20)
        return {
            "items": products,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": math.ceil(total / limit) if limit else 1,
        }

    async def get_public_product(self, store_id: uuid.UUID, product_id: uuid.UUID):
        product = await self.product_repo.get_by_id(product_id, store_id)
        if not product or product.status != "active":
            raise NotFoundError("Product not found")
        return product
