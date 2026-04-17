from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from core.database import get_db
from app.auth.admin_auth_use_case import AdminAuthUseCase
from app.auth.customer_auth_use_case import CustomerAuthUseCase
from schemas.auth_schemas import (
    RegisterAdminRequest, RegisterCustomerRequest, LoginRequest,
    AdminAuthResponse, CustomerAuthResponse, RefreshRequest, AdminOut, CustomerOut, StoreOut,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/admin/register", response_model=AdminAuthResponse, status_code=201)
async def admin_register(body: RegisterAdminRequest, db: AsyncSession = Depends(get_db)):
    uc = AdminAuthUseCase(db)
    result = await uc.register(body.email, body.password, body.name, body.store_name, body.store_slug)
    return AdminAuthResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        admin=AdminOut.model_validate(result["admin"]),
        store=StoreOut.from_store(result["store"]) if result["store"] else None,
    )


@router.post("/admin/login", response_model=AdminAuthResponse)
async def admin_login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    uc = AdminAuthUseCase(db)
    result = await uc.login(body.email, body.password)
    return AdminAuthResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        admin=AdminOut.model_validate(result["admin"]),
        store=StoreOut.from_store(result["store"]) if result["store"] else None,
    )


@router.post("/customer/register", response_model=CustomerAuthResponse, status_code=201)
async def customer_register(body: RegisterCustomerRequest, db: AsyncSession = Depends(get_db)):
    uc = CustomerAuthUseCase(db)
    result = await uc.register(body.email, body.password, body.name)
    return CustomerAuthResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        customer=CustomerOut.model_validate(result["customer"]),
    )


@router.post("/customer/login", response_model=CustomerAuthResponse)
async def customer_login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    uc = CustomerAuthUseCase(db)
    result = await uc.login(body.email, body.password)
    return CustomerAuthResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        customer=CustomerOut.model_validate(result["customer"]),
    )


@router.post("/refresh")
async def refresh_token(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    # Try admin first, then customer
    try:
        from core.security import decode_token
        payload = decode_token(body.refresh_token)
        role = payload.get("role")
        if role == "admin":
            uc = AdminAuthUseCase(db)
            return await uc.refresh(body.refresh_token)
        else:
            uc = CustomerAuthUseCase(db)
            return await uc.refresh(body.refresh_token)
    except Exception:
        from domain.exceptions import UnauthorizedError
        raise UnauthorizedError("Invalid refresh token")


@router.post("/logout", status_code=204)
async def logout(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        from core.security import decode_token
        payload = decode_token(body.refresh_token)
        role = payload.get("role")
        if role == "admin":
            uc = AdminAuthUseCase(db)
            await uc.logout(body.refresh_token)
        else:
            uc = CustomerAuthUseCase(db)
            await uc.logout(body.refresh_token)
    except Exception:
        pass
