import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from domain.models import Store, StoreMember, Plan


class StoreRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_admin_id(self, admin_id: uuid.UUID) -> Store | None:
        result = await self.db.execute(
            select(Store)
            .options(selectinload(Store.plan))
            .where(Store.admin_id == admin_id)
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, store_id: uuid.UUID) -> Store | None:
        result = await self.db.execute(
            select(Store)
            .options(selectinload(Store.plan))
            .where(Store.id == store_id)
        )
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Store | None:
        result = await self.db.execute(select(Store).where(Store.slug == slug))
        return result.scalar_one_or_none()

    async def create(self, admin_id: uuid.UUID, name: str, slug: str) -> Store:
        store = Store(admin_id=admin_id, name=name, slug=slug)
        self.db.add(store)
        await self.db.flush()
        await self.db.refresh(store)
        return store

    async def update(self, store: Store, data: dict) -> Store:
        for key, value in data.items():
            if value is not None:
                setattr(store, key, value)
        await self.db.flush()
        await self.db.refresh(store)
        return store

    async def add_member(self, store_id: uuid.UUID, admin_id: uuid.UUID, role: str, invited_by: uuid.UUID) -> StoreMember:
        member = StoreMember(store_id=store_id, admin_id=admin_id, role=role, invited_by=invited_by)
        self.db.add(member)
        await self.db.flush()
        return member

    async def get_members(self, store_id: uuid.UUID) -> list[StoreMember]:
        result = await self.db.execute(
            select(StoreMember).where(StoreMember.store_id == store_id)
        )
        return list(result.scalars().all())

    async def remove_member(self, store_id: uuid.UUID, admin_id: uuid.UUID) -> None:
        result = await self.db.execute(
            select(StoreMember).where(
                StoreMember.store_id == store_id,
                StoreMember.admin_id == admin_id,
            )
        )
        member = result.scalar_one_or_none()
        if member:
            await self.db.delete(member)
            await self.db.flush()

    async def get_all_plans(self) -> list[Plan]:
        result = await self.db.execute(select(Plan))
        return list(result.scalars().all())

    async def get_plan(self, plan_id: str) -> Plan | None:
        result = await self.db.execute(select(Plan).where(Plan.id == plan_id))
        return result.scalar_one_or_none()
