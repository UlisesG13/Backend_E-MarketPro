from pydantic import BaseModel, EmailStr
from typing import Optional
from decimal import Decimal
import uuid
from datetime import datetime


class StoreOut(BaseModel):
    id: uuid.UUID
    admin_id: uuid.UUID
    plan_id: str
    name: str
    slug: str
    description: Optional[str]
    logo: Optional[str]
    banner: Optional[str]
    address: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    custom_domain: Optional[str]
    theme_primary_color: str
    stripe_account_id: Optional[str]
    subscription_status: str
    subscription_expires_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class StoreUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    logo: Optional[str] = None
    banner: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    theme_primary_color: Optional[str] = None


class PlanOut(BaseModel):
    id: str
    name: str
    price_monthly: Decimal
    max_products: Optional[int]
    max_admin_users: Optional[int]
    has_advanced_analytics: bool
    has_custom_domain: bool
    has_csv_import_export: bool
    has_extended_media: bool
    payment_commission_percent: Decimal
    payment_commission_fixed: Decimal

    model_config = {"from_attributes": True}


class StorePlanResponse(BaseModel):
    plan: PlanOut
    subscription_status: str
    subscription_expires_at: Optional[datetime]
    features: dict


class InviteMemberRequest(BaseModel):
    admin_id: uuid.UUID
    role: str = "manager"


class MemberOut(BaseModel):
    id: uuid.UUID
    admin_id: uuid.UUID
    store_id: uuid.UUID
    role: str
    invited_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class PublicStoreOut(BaseModel):
    name: str
    slug: str
    description: Optional[str]
    logo: Optional[str]
    banner: Optional[str]
    theme_primary_color: str

    model_config = {"from_attributes": True}
