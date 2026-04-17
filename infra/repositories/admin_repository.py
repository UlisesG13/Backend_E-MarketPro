import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from domain.models import Admin, RefreshToken
from core.security import hash_token
from datetime import datetime, timezone


class AdminRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str) -> Admin | None:
        result = await self.db.execute(select(Admin).where(Admin.email == email))
        return result.scalar_one_or_none()

    async def get_by_id(self, admin_id: uuid.UUID) -> Admin | None:
        result = await self.db.execute(select(Admin).where(Admin.id == admin_id))
        return result.scalar_one_or_none()

    async def create(self, email: str, hashed_password: str, name: str) -> Admin:
        admin = Admin(email=email, hashed_password=hashed_password, name=name)
        self.db.add(admin)
        await self.db.flush()
        await self.db.refresh(admin)
        return admin

    async def save_refresh_token(self, admin_id: uuid.UUID, token: str, expires_at: datetime) -> None:
        rt = RefreshToken(
            admin_id=admin_id,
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
