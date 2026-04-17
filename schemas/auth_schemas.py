from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
import uuid


class RegisterAdminRequest(BaseModel):
    email: EmailStr
    password: str
    name: str
    store_name: str
    store_slug: str

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class RegisterCustomerRequest(BaseModel):
    email: EmailStr
    password: str
    name: str

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AdminOut(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    role: str
    avatar: Optional[str]
    is_active: bool

    model_config = {"from_attributes": True}


class StoreOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    plan_id: str
    logo: Optional[str] = None
    banner: Optional[str] = None
    description: Optional[str] = None
    theme_primary_color: str = "#6366f1"
    subscription_status: str = "active"
    stripe_charges_enabled: bool = False

    @classmethod
    def from_store(cls, store) -> "StoreOut":
        return cls(
            id=store.id,
            name=store.name,
            slug=store.slug,
            plan_id=store.plan_id,
            logo=store.logo,
            banner=store.banner,
            description=store.description,
            theme_primary_color=store.theme_primary_color,
            subscription_status=store.subscription_status,
            stripe_charges_enabled=store.stripe_account_id is not None,
        )


class CustomerOut(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    phone: Optional[str]
    avatar: Optional[str]
    is_active: bool

    model_config = {"from_attributes": True}


class AdminAuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    admin: AdminOut
    store: Optional[StoreOut] = None


class CustomerAuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    customer: CustomerOut


class RefreshRequest(BaseModel):
    refresh_token: str
