from pydantic import BaseModel, EmailStr
from typing import Optional, List
from decimal import Decimal
import uuid
from datetime import datetime


class ShippingAddress(BaseModel):
    recipient: str
    phone: str
    street: str
    city: str
    state: str
    zip_code: str
    references: Optional[str] = None


class CheckoutItemRequest(BaseModel):
    product_id: uuid.UUID
    quantity: int


class CheckoutRequest(BaseModel):
    store_id: uuid.UUID
    items: List[CheckoutItemRequest]
    shipping_address: ShippingAddress
    customer_email: Optional[EmailStr] = None
    customer_name: Optional[str] = None
    notes: Optional[str] = None


class OrderItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    product_image: Optional[str]
    unit_price: Decimal
    quantity: int
    subtotal: Decimal

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: uuid.UUID
    store_id: uuid.UUID
    customer_id: Optional[uuid.UUID]
    customer_email: str
    customer_name: str
    status: str
    subtotal: Decimal
    platform_commission: Decimal
    total: Decimal
    payment_intent_id: Optional[str]
    payment_status: str
    shipping_address: dict
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemOut] = []

    model_config = {"from_attributes": True}


class OrderListResponse(BaseModel):
    items: List[OrderOut]
    total: int
    page: int
    limit: int
    pages: int


class OrderStatusUpdate(BaseModel):
    status: str


class OrderStatsSummary(BaseModel):
    total_revenue: Decimal
    total_orders: int
    avg_ticket: Decimal
    month: str


class CustomerAddressCreate(BaseModel):
    label: str
    recipient: str
    phone: str
    street: str
    city: str
    state: str
    zip_code: str
    references: Optional[str] = None
    is_default: bool = False


class CustomerAddressOut(BaseModel):
    id: uuid.UUID
    customer_id: uuid.UUID
    label: str
    recipient: str
    phone: str
    street: str
    city: str
    state: str
    zip_code: str
    references: Optional[str]
    is_default: bool

    model_config = {"from_attributes": True}
