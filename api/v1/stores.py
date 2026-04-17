import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from core.database import get_db
from api.v1.dependencies import get_current_admin
from app.stores.store_use_case import StoreUseCase
from schemas.store_schemas import StoreOut, StoreUpdate, StorePlanResponse, InviteMemberRequest, MemberOut, PlanOut
from domain.models import Admin
from typing import List

router = APIRouter(prefix="/stores", tags=["Stores"])


@router.get("/me", response_model=StoreOut)
async def get_my_store(
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = StoreUseCase(db)
    return await uc.get_my_store(admin.id)


@router.put("/me", response_model=StoreOut)
async def update_my_store(
    body: StoreUpdate,
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = StoreUseCase(db)
    return await uc.update_store(admin.id, body.model_dump(exclude_none=True))


@router.get("/me/plan", response_model=StorePlanResponse)
async def get_my_plan(
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = StoreUseCase(db)
    data = await uc.get_plan(admin.id)
    return StorePlanResponse(
        plan=PlanOut.model_validate(data["plan"]),
        subscription_status=data["subscription_status"],
        subscription_expires_at=data["subscription_expires_at"],
        features=data["features"],
    )


@router.post("/me/members", response_model=MemberOut, status_code=201)
async def invite_member(
    body: InviteMemberRequest,
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = StoreUseCase(db)
    return await uc.invite_member(admin.id, body.admin_id, body.role)


@router.get("/me/members", response_model=List[MemberOut])
async def list_members(
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = StoreUseCase(db)
    return await uc.get_members(admin.id)


@router.delete("/me/members/{target_admin_id}", status_code=204)
async def remove_member(
    target_admin_id: uuid.UUID,
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = StoreUseCase(db)
    await uc.remove_member(admin.id, target_admin_id)
