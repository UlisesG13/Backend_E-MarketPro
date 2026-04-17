from fastapi import APIRouter, Depends, Request, Header
from sqlalchemy.ext.asyncio import AsyncSession
from core.database import get_db
from api.v1.dependencies import get_current_admin
from app.subscriptions.subscription_use_case import SubscriptionUseCase
from infra.stripe_payment_adapter import StripePaymentAdapter
from schemas.subscription_schemas import (
    PlanListItem, PlanFeatures, UpgradeRequest, CheckoutSessionResponse, CurrentSubscriptionResponse,
)
from domain.models import Admin, Plan
from typing import List

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


def _plan_to_schema(plan: Plan) -> PlanListItem:
    return PlanListItem(
        id=plan.id,
        name=plan.name,
        price_monthly=plan.price_monthly,
        features=PlanFeatures(
            max_products=plan.max_products,
            max_admin_users=plan.max_admin_users,
            has_advanced_analytics=plan.has_advanced_analytics,
            has_custom_domain=plan.has_custom_domain,
            has_csv_import_export=plan.has_csv_import_export,
            has_extended_media=plan.has_extended_media,
            payment_commission_percent=plan.payment_commission_percent,
            payment_commission_fixed=plan.payment_commission_fixed,
        ),
    )


@router.get("/plans", response_model=List[PlanListItem])
async def list_plans(db: AsyncSession = Depends(get_db)):
    uc = SubscriptionUseCase(db, StripePaymentAdapter())
    plans = await uc.list_plans()
    return [_plan_to_schema(p) for p in plans]


@router.get("/current", response_model=CurrentSubscriptionResponse)
async def current_subscription(
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = SubscriptionUseCase(db, StripePaymentAdapter())
    return await uc.get_current(admin.id)


@router.post("/upgrade", response_model=CheckoutSessionResponse)
async def upgrade_plan(
    body: UpgradeRequest,
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = SubscriptionUseCase(db, StripePaymentAdapter())
    url = await uc.upgrade(admin.id, body.plan_id, body.success_url, body.cancel_url)
    return CheckoutSessionResponse(checkout_url=url)


@router.post("/webhook", status_code=200)
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(..., alias="stripe-signature"),
    db: AsyncSession = Depends(get_db),
):
    payload = await request.body()
    uc = SubscriptionUseCase(db, StripePaymentAdapter())
    await uc.handle_webhook(payload, stripe_signature)
    return {"received": True}
