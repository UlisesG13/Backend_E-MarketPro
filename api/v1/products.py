import uuid
from fastapi import APIRouter, Depends, Query, UploadFile, File
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from core.database import get_db
from api.v1.dependencies import get_current_admin, get_store_id_from_header, require_feature
from app.products.product_use_case import ProductUseCase
from app.stores.store_use_case import StoreUseCase
from schemas.product_schemas import (
    ProductCreate, ProductUpdate, ProductStatusUpdate,
    ProductOut, ProductListResponse, ProductCountResponse,
)
from domain.models import Admin

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=ProductListResponse)
async def list_products(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = ProductUseCase(db)
    return await uc.list_products(store_id, page=page, limit=limit, status=status, category=category, search=search)


@router.get("/count", response_model=ProductCountResponse)
async def count_products(
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = ProductUseCase(db)
    total = await uc.count_active(store_id)
    return ProductCountResponse(total_active=total)


@router.get("/export-csv", response_class=PlainTextResponse)
async def export_csv(
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    _: None = Depends(require_feature("has_csv_import_export")),
    db: AsyncSession = Depends(get_db),
):
    uc = ProductUseCase(db)
    store = await StoreUseCase(db).get_my_store(admin.id)
    csv_content = await uc.export_csv(store_id, store.plan_id)
    return PlainTextResponse(csv_content, media_type="text/csv")


@router.post("/import-csv", status_code=201)
async def import_csv(
    file: UploadFile = File(...),
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    _: None = Depends(require_feature("has_csv_import_export")),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    uc = ProductUseCase(db)
    count = await uc.import_csv(store_id, content.decode("utf-8"))
    return {"imported": count}


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(
    product_id: uuid.UUID,
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = ProductUseCase(db)
    return await uc.get_product(store_id, product_id)


@router.post("", response_model=ProductOut, status_code=201)
async def create_product(
    body: ProductCreate,
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = ProductUseCase(db)
    return await uc.create_product(store_id, body.model_dump())


@router.put("/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: uuid.UUID,
    body: ProductUpdate,
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = ProductUseCase(db)
    return await uc.update_product(store_id, product_id, body.model_dump())


@router.patch("/{product_id}/status", response_model=ProductOut)
async def update_product_status(
    product_id: uuid.UUID,
    body: ProductStatusUpdate,
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = ProductUseCase(db)
    return await uc.update_status(store_id, product_id, body.status)


@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: uuid.UUID,
    store_id: uuid.UUID = Depends(get_store_id_from_header),
    admin: Admin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    uc = ProductUseCase(db)
    await uc.delete_product(store_id, product_id)
