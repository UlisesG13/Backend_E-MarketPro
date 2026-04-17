import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from core.database import get_db
from api.v1.dependencies import get_current_admin, get_current_customer, get_store_id_from_header
from app.orders.order_use_case import OrderUseCase, CustomerProfileUseCase
from schemas.order_schemas import (
    OrderOut, OrderListResponse, OrderStatusUpdate, OrderStatsSummary,
    CheckoutRequest, CustomerAddressCreate, CustomerAddressOut,
)
from schemas.auth_schemas import CustomerOut
from domain.models import Admin, Customer
from typing import List

admin_router = APIRouter(prefix="/orders", tags=["Orders - Admin"])
customer_router = APIRouter(prefix="/customer", tags=["Orders - Customer"])


@admin_router.get("", response_model=OrderListResponse)
async def list_orders(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    search: Optional[str] = None,
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = OrderUseCase(db)
    return await uc.list_admin_orders(store_id, page, limit, status=status, date_from=date_from, date_to=date_to, search=search)


@admin_router.get("/stats/summary", response_model=OrderStatsSummary)
async def orders_summary(
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = OrderUseCase(db)
    return await uc.get_monthly_stats(store_id)


@admin_router.get("/{order_id}", response_model=OrderOut)
async def get_order(
    order_id: uuid.UUID,
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = OrderUseCase(db)
    return await uc.get_admin_order(store_id, order_id)


@admin_router.patch("/{order_id}/status", response_model=OrderOut)
async def update_order_status(
    order_id: uuid.UUID,
    body: OrderStatusUpdate,
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = OrderUseCase(db)
    return await uc.update_order_status(store_id, order_id, body.status)


# Customer order endpoints
@customer_router.post("/checkout", status_code=201)
async def checkout(
    body: CheckoutRequest,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    uc = OrderUseCase(db)
    result = await uc.checkout(
        store_id=body.store_id,
        customer_id=customer.id,
        customer_email=customer.email,
        customer_name=customer.name,
        items_request=body.items,
        shipping_address=body.shipping_address.model_dump(),
        notes=body.notes,
    )
    return {"order_id": str(result["order"].id), "checkout_url": result["checkout_url"]}


@customer_router.get("/orders", response_model=OrderListResponse)
async def customer_orders(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    uc = OrderUseCase(db)
    return await uc.list_customer_orders(customer.id, page, limit)


@customer_router.get("/orders/{order_id}", response_model=OrderOut)
async def customer_order_detail(
    order_id: uuid.UUID,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    uc = OrderUseCase(db)
    return await uc.get_customer_order(customer.id, order_id)


@customer_router.get("/me", response_model=CustomerOut)
async def customer_profile(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    uc = CustomerProfileUseCase(db)
    return CustomerOut.model_validate(await uc.get_profile(customer.id))


@customer_router.put("/me", response_model=CustomerOut)
async def update_customer_profile(
    body: dict,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    uc = CustomerProfileUseCase(db)
    return CustomerOut.model_validate(await uc.update_profile(customer.id, body))


@customer_router.get("/me/addresses", response_model=List[CustomerAddressOut])
async def customer_addresses(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    uc = CustomerProfileUseCase(db)
    return await uc.get_addresses(customer.id)


@customer_router.post("/me/addresses", response_model=CustomerAddressOut, status_code=201)
async def add_address(
    body: CustomerAddressCreate,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    uc = CustomerProfileUseCase(db)
    return await uc.add_address(customer.id, body)


@customer_router.put("/me/addresses/{address_id}", response_model=CustomerAddressOut)
async def update_address(
    address_id: uuid.UUID,
    body: CustomerAddressCreate,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    uc = CustomerProfileUseCase(db)
    return await uc.update_address(customer.id, address_id, body.model_dump())


@customer_router.delete("/me/addresses/{address_id}", status_code=204)
async def delete_address(
    address_id: uuid.UUID,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    uc = CustomerProfileUseCase(db)
    await uc.delete_address(customer.id, address_id)
