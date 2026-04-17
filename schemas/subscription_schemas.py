from pydantic import BaseModel
from typing import List, Optional
from decimal import Decimal
from datetime import datetime


class PlanFeatures(BaseModel):
    max_products: Optional[int]
    max_admin_users: Optional[int]
    has_advanced_analytics: bool
    has_custom_domain: bool
    has_csv_import_export: bool
    has_extended_media: bool
    payment_commission_percent: Decimal
    payment_commission_fixed: Decimal


class PlanListItem(BaseModel):
    id: str
    name: str
    price_monthly: Decimal
    features: PlanFeatures

    model_config = {"from_attributes": True}


class UpgradeRequest(BaseModel):
    plan_id: str
    success_url: str
    cancel_url: str


class CheckoutSessionResponse(BaseModel):
    checkout_url: str


class CurrentSubscriptionResponse(BaseModel):
    plan_id: str
    plan_name: str
    subscription_status: str
    subscription_expires_at: Optional[datetime]
    price_monthly: Decimal
