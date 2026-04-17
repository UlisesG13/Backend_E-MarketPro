import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from infra.repositories.store_repository import StoreRepository
from infra.repositories.admin_repository import AdminRepository
from domain.exceptions import NotFoundError, ForbiddenError, FeatureNotAvailableError
from domain.models import Store, Plan


class StoreUseCase:
    def __init__(self, db: AsyncSession):
        self.store_repo = StoreRepository(db)
        self.admin_repo = AdminRepository(db)
        self.db = db

    async def get_my_store(self, admin_id: uuid.UUID) -> Store:
        store = await self.store_repo.get_by_admin_id(admin_id)
        if not store:
            raise NotFoundError("Store not found")
        return store

    async def update_store(self, admin_id: uuid.UUID, data: dict) -> Store:
        store = await self.get_my_store(admin_id)
        updated = await self.store_repo.update(store, {k: v for k, v in data.items() if v is not None})
        await self.db.commit()
        return updated

    async def get_plan(self, admin_id: uuid.UUID) -> dict:
        store = await self.get_my_store(admin_id)
        plan = store.plan
        return {
            "plan": plan,
            "subscription_status": store.subscription_status,
            "subscription_expires_at": store.subscription_expires_at,
            "features": {
                "max_products": plan.max_products,
                "has_advanced_analytics": plan.has_advanced_analytics,
                "has_custom_domain": plan.has_custom_domain,
                "has_csv_import_export": plan.has_csv_import_export,
                "has_extended_media": plan.has_extended_media,
            },
        }

    async def invite_member(self, admin_id: uuid.UUID, target_admin_id: uuid.UUID, role: str) -> dict:
        store = await self.get_my_store(admin_id)
        if store.plan_id == "basic":
            raise FeatureNotAvailableError("Store members require Pro or Enterprise plan")

        target = await self.admin_repo.get_by_id(target_admin_id)
        if not target:
            raise NotFoundError("Admin not found")

        member = await self.store_repo.add_member(store.id, target_admin_id, role, admin_id)
        await self.db.commit()
        return member

    async def get_members(self, admin_id: uuid.UUID) -> list:
        store = await self.get_my_store(admin_id)
        return await self.store_repo.get_members(store.id)

    async def remove_member(self, admin_id: uuid.UUID, target_admin_id: uuid.UUID) -> None:
        store = await self.get_my_store(admin_id)
        await self.store_repo.remove_member(store.id, target_admin_id)
        await self.db.commit()

    async def get_public_store(self, slug: str) -> Store:
        store = await self.store_repo.get_by_slug(slug)
        if not store:
            raise NotFoundError("Store not found")
        return store
