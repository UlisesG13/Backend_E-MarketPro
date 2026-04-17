from pydantic import BaseModel, field_validator
from typing import Optional, List
from decimal import Decimal
import uuid
from datetime import datetime


class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price: Decimal
    compare_price: Optional[Decimal] = None
    sku: Optional[str] = None
    stock: int = 0
    category: Optional[str] = None
    images: List[str] = []
    status: str = "draft"

    @field_validator("price")
    @classmethod
    def price_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Price must be positive")
        return v

    @field_validator("status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        if v not in ("active", "draft", "archived"):
            raise ValueError("Status must be active, draft, or archived")
        return v


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[Decimal] = None
    compare_price: Optional[Decimal] = None
    sku: Optional[str] = None
    stock: Optional[int] = None
    category: Optional[str] = None
    images: Optional[List[str]] = None
    status: Optional[str] = None


class ProductStatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        if v not in ("active", "draft", "archived"):
            raise ValueError("Status must be active, draft, or archived")
        return v


class ProductOut(BaseModel):
    id: uuid.UUID
    store_id: uuid.UUID
    name: str
    description: Optional[str]
    price: Decimal
    compare_price: Optional[Decimal]
    sku: Optional[str]
    stock: int
    category: Optional[str]
    images: List[str]
    status: str
    rating: Decimal
    reviews_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    items: List[ProductOut]
    total: int
    page: int
    limit: int
    pages: int


class ProductCountResponse(BaseModel):
    total_active: int
