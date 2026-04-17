import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from core.database import get_db
from app.stores.store_use_case import StoreUseCase
from app.products.product_use_case import ProductUseCase
from infra.repositories.store_repository import StoreRepository
from schemas.store_schemas import PublicStoreOut
from schemas.product_schemas import ProductOut, ProductListResponse

router = APIRouter(prefix="/store", tags=["Public Store"])


@router.get("/{slug}", response_model=PublicStoreOut)
async def get_public_store(slug: str, db: AsyncSession = Depends(get_db)):
    uc = StoreUseCase(db)
    store = await uc.get_public_store(slug)
    return PublicStoreOut.model_validate(store)


@router.get("/{slug}/products", response_model=ProductListResponse)
async def get_store_catalog(
    slug: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    category: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    store_repo = StoreRepository(db)
    store = await store_repo.get_by_slug(slug)
    if not store:
        from domain.exceptions import NotFoundError
        raise NotFoundError("Store not found")
    uc = ProductUseCase(db)
    return await uc.list_public(store.id, page=page, limit=limit, search=search, category=category)


@router.get("/{slug}/products/{product_id}", response_model=ProductOut)
async def get_store_product(
    slug: str,
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    store_repo = StoreRepository(db)
    store = await store_repo.get_by_slug(slug)
    if not store:
        from domain.exceptions import NotFoundError
        raise NotFoundError("Store not found")
    uc = ProductUseCase(db)
    return await uc.get_public_product(store.id, product_id)


@router.get("/{slug}/search", response_model=ProductListResponse)
async def search_store_products(
    slug: str,
    q: str = Query(..., min_length=1),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    store_repo = StoreRepository(db)
    store = await store_repo.get_by_slug(slug)
    if not store:
        from domain.exceptions import NotFoundError
        raise NotFoundError("Store not found")
    uc = ProductUseCase(db)
    return await uc.list_public(store.id, page=page, limit=limit, search=q)
