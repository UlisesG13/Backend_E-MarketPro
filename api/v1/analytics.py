import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from core.database import get_db
from api.v1.dependencies import get_current_admin, get_store_id_from_header
from app.analytics.analytics_use_case import AnalyticsUseCase
from schemas.analytics_schemas import DashboardResponse, FinancialReportResponse, OrdersByStatusResponse
from domain.models import Admin

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardResponse)
async def dashboard(
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = AnalyticsUseCase(db)
    return await uc.get_dashboard(store_id)


@router.get("/financial", response_model=FinancialReportResponse)
async def financial_report(
    date_from: datetime = Query(...),
    date_to: datetime = Query(...),
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = AnalyticsUseCase(db)
    return await uc.get_financial(store_id, date_from, date_to)


@router.get("/orders-by-status", response_model=OrdersByStatusResponse)
async def orders_by_status(
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = AnalyticsUseCase(db)
    return await uc.get_orders_by_status(store_id)
