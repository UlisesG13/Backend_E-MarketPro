from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from infra.repositories.order_repository import CustomerRepository
from core.security import hash_password, verify_password, create_access_token, create_refresh_token
from core.config import settings
from domain.exceptions import UnauthorizedError, ConflictError
import uuid


class CustomerAuthUseCase:
    def __init__(self, db: AsyncSession):
        self.customer_repo = CustomerRepository(db)
        self.db = db

    async def register(self, email: str, password: str, name: str) -> dict:
        if await self.customer_repo.get_by_email(email):
            raise ConflictError("Email already registered")

        customer = await self.customer_repo.create(
            email=email,
            hashed_password=hash_password(password),
            name=name,
        )
        await self.db.commit()
        tokens = await self._issue_tokens(customer.id)
        return {**tokens, "customer": customer}

    async def login(self, email: str, password: str) -> dict:
        customer = await self.customer_repo.get_by_email(email)
        if not customer or not verify_password(password, customer.hashed_password):
            raise UnauthorizedError("Invalid credentials")
        if not customer.is_active:
            raise UnauthorizedError("Account is inactive")

        tokens = await self._issue_tokens(customer.id)
        await self.db.commit()
        return {**tokens, "customer": customer}

    async def refresh(self, refresh_token: str) -> dict:
        rt = await self.customer_repo.get_refresh_token(refresh_token)
        if not rt or rt.is_revoked or rt.expires_at < datetime.now(timezone.utc):
            raise UnauthorizedError("Invalid or expired refresh token")

        await self.customer_repo.revoke_refresh_token(refresh_token)
        tokens = await self._issue_tokens(rt.customer_id)
        await self.db.commit()
        return tokens

    async def logout(self, refresh_token: str) -> None:
        await self.customer_repo.revoke_refresh_token(refresh_token)
        await self.db.commit()

    async def _issue_tokens(self, customer_id: uuid.UUID) -> dict:
        payload = {"sub": str(customer_id), "role": "customer"}
        access_token = create_access_token(payload)
        refresh_token = create_refresh_token(payload)
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        await self.customer_repo.save_refresh_token(customer_id, refresh_token, expires_at)
        return {"access_token": access_token, "refresh_token": refresh_token}
