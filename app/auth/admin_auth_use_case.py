from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from infra.repositories.admin_repository import AdminRepository
from infra.repositories.store_repository import StoreRepository
from core.security import hash_password, verify_password, create_access_token, create_refresh_token
from core.config import settings
from domain.exceptions import UnauthorizedError, ConflictError
import uuid


class AdminAuthUseCase:
    def __init__(self, db: AsyncSession):
        self.admin_repo = AdminRepository(db)
        self.store_repo = StoreRepository(db)
        self.db = db

    async def register(self, email: str, password: str, name: str, store_name: str, store_slug: str) -> dict:
        if await self.admin_repo.get_by_email(email):
            raise ConflictError("Email already registered")
        if await self.store_repo.get_by_slug(store_slug):
            raise ConflictError("Store slug already taken")

        admin = await self.admin_repo.create(
            email=email,
            hashed_password=hash_password(password),
            name=name,
        )
        store = await self.store_repo.create(
            admin_id=admin.id,
            name=store_name,
            slug=store_slug,
        )
        await self.db.commit()

        tokens = await self._issue_tokens(admin.id, store.id)
        return {**tokens, "admin": admin, "store": store}

    async def login(self, email: str, password: str) -> dict:
        admin = await self.admin_repo.get_by_email(email)
        if not admin or not verify_password(password, admin.hashed_password):
            raise UnauthorizedError("Invalid credentials")
        if not admin.is_active:
            raise UnauthorizedError("Account is inactive")

        store = await self.store_repo.get_by_admin_id(admin.id)
        tokens = await self._issue_tokens(admin.id, store.id if store else None)
        await self.db.commit()
        return {**tokens, "admin": admin, "store": store}

    async def refresh(self, refresh_token: str) -> dict:
        rt = await self.admin_repo.get_refresh_token(refresh_token)
        if not rt or rt.is_revoked or rt.expires_at < datetime.now(timezone.utc):
            raise UnauthorizedError("Invalid or expired refresh token")

        admin = await self.admin_repo.get_by_id(rt.admin_id)
        if not admin:
            raise UnauthorizedError("Admin not found")

        await self.admin_repo.revoke_refresh_token(refresh_token)
        store = await self.store_repo.get_by_admin_id(admin.id)
        tokens = await self._issue_tokens(admin.id, store.id if store else None)
        await self.db.commit()
        return tokens

    async def logout(self, refresh_token: str) -> None:
        await self.admin_repo.revoke_refresh_token(refresh_token)
        await self.db.commit()

    async def _issue_tokens(self, admin_id: uuid.UUID, store_id: uuid.UUID | None) -> dict:
        payload = {"sub": str(admin_id), "role": "admin", "store_id": str(store_id) if store_id else None}
        access_token = create_access_token(payload)
        refresh_token = create_refresh_token(payload)

        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        await self.admin_repo.save_refresh_token(admin_id, refresh_token, expires_at)
        return {"access_token": access_token, "refresh_token": refresh_token}
