import uuid
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError
from core.database import get_db
from core.security import decode_token
from domain.exceptions import UnauthorizedError, FeatureNotAvailableError, PlanLimitExceededError
from infra.repositories.admin_repository import AdminRepository
from infra.repositories.order_repository import CustomerRepository
from infra.repositories.store_repository import StoreRepository
from infra.repositories.product_repository import ProductRepository
from domain.models import Admin, Customer

bearer_scheme = HTTPBearer()


async def get_current_admin(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Admin:
    token = credentials.credentials
    try:
        payload = decode_token(token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    if payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    admin_id = payload.get("sub")
    if not admin_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    repo = AdminRepository(db)
    admin = await repo.get_by_id(uuid.UUID(admin_id))
    if not admin or not admin.is_active:
        raise HTTPException(status_code=401, detail="Admin not found or inactive")

    return admin


async def get_current_customer(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Customer:
    token = credentials.credentials
    try:
        payload = decode_token(token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    if payload.get("role") != "customer":
        raise HTTPException(status_code=403, detail="Customer access required")

    customer_id = payload.get("sub")
    if not customer_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    repo = CustomerRepository(db)
    customer = await repo.get_by_id(uuid.UUID(customer_id))
    if not customer or not customer.is_active:
        raise HTTPException(status_code=401, detail="Customer not found or inactive")

    return customer


async def get_store_id_from_header(
    x_store_id: str = Header(..., alias="X-Store-ID"),
) -> uuid.UUID:
    try:
        return uuid.UUID(x_store_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid X-Store-ID header")


async def check_product_limit(
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    db: AsyncSession = Depends(get_db),
) -> None:
    store_repo = StoreRepository(db)
    store = await store_repo.get_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    if store.plan_id == "basic":
        product_repo = ProductRepository(db)
        count = await product_repo.count_active(store_id)
        if count >= 100:
            raise HTTPException(
                status_code=422,
                detail="Basic plan allows a maximum of 100 active products",
            )


def require_feature(feature_name: str):
    async def dependency(
        store_id: uuid.UUID = Depends(get_store_id_from_header),
        db: AsyncSession = Depends(get_db),
    ) -> None:
        store_repo = StoreRepository(db)
        store = await store_repo.get_by_id(store_id)
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
        plan = store.plan
        if not getattr(plan, feature_name, False):
            raise HTTPException(
                status_code=403,
                detail=f"Feature '{feature_name}' is not available on your current plan",
            )
    return dependency
