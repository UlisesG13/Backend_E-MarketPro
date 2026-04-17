import pytest
from decimal import Decimal
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from domain.models import Store, Product, Admin
from core.security import create_access_token

pytestmark = pytest.mark.asyncio


def _admin_token_for_store(admin_id, store_id) -> str:
    return create_access_token({"sub": str(admin_id), "role": "admin", "store_id": str(store_id)})


async def test_create_product_success_pro_plan(client: AsyncClient, store_pro: Store, db: AsyncSession):
    from infra.repositories.admin_repository import AdminRepository
    repo = AdminRepository(db)
    admin = await repo.get_by_id(store_pro.admin_id)
    token = _admin_token_for_store(admin.id, store_pro.id)

    response = await client.post(
        "/api/v1/products",
        json={"name": "Test Product", "price": "19.99", "stock": 50},
        headers={"Authorization": f"Bearer {token}", "X-Store-ID": str(store_pro.id)},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Product"
    assert data["store_id"] == str(store_pro.id)


async def test_create_product_basic_plan_limit_reached(client: AsyncClient, store_basic: Store, db: AsyncSession):
    # Fill up to limit
    for i in range(100):
        p = Product(store_id=store_basic.id, name=f"P{i}", price=Decimal("1.00"), status="active", stock=1)
        db.add(p)
    await db.commit()

    from infra.repositories.admin_repository import AdminRepository
    repo = AdminRepository(db)
    admin = await repo.get_by_id(store_basic.admin_id)
    token = _admin_token_for_store(admin.id, store_basic.id)

    response = await client.post(
        "/api/v1/products",
        json={"name": "Over Limit Product", "price": "9.99", "stock": 1, "status": "active"},
        headers={"Authorization": f"Bearer {token}", "X-Store-ID": str(store_basic.id)},
    )
    assert response.status_code == 422


async def test_create_product_basic_plan_under_limit(client: AsyncClient, store_basic: Store, db: AsyncSession):
    # Remove all active products first (use a fresh store scenario via db)
    from sqlalchemy import delete
    await db.execute(delete(Product).where(Product.store_id == store_basic.id))
    await db.commit()

    from infra.repositories.admin_repository import AdminRepository
    repo = AdminRepository(db)
    admin = await repo.get_by_id(store_basic.admin_id)
    token = _admin_token_for_store(admin.id, store_basic.id)

    response = await client.post(
        "/api/v1/products",
        json={"name": "Within Limit", "price": "5.00", "stock": 10},
        headers={"Authorization": f"Bearer {token}", "X-Store-ID": str(store_basic.id)},
    )
    assert response.status_code == 201


async def test_list_products_only_from_own_store(
    client: AsyncClient, store_basic: Store, store_pro: Store, db: AsyncSession
):
    p1 = Product(store_id=store_basic.id, name="Store A Product", price=Decimal("10.00"), status="active", stock=5)
    p2 = Product(store_id=store_pro.id, name="Store B Product", price=Decimal("20.00"), status="active", stock=5)
    db.add_all([p1, p2])
    await db.commit()

    from infra.repositories.admin_repository import AdminRepository
    repo = AdminRepository(db)
    admin = await repo.get_by_id(store_basic.admin_id)
    token = _admin_token_for_store(admin.id, store_basic.id)

    response = await client.get(
        "/api/v1/products",
        headers={"Authorization": f"Bearer {token}", "X-Store-ID": str(store_basic.id)},
    )
    assert response.status_code == 200
    items = response.json()["items"]
    store_ids = {item["store_id"] for item in items}
    assert store_ids == {str(store_basic.id)}


async def test_csv_export_requires_enterprise(client: AsyncClient, store_basic: Store, db: AsyncSession):
    from infra.repositories.admin_repository import AdminRepository
    repo = AdminRepository(db)
    admin = await repo.get_by_id(store_basic.admin_id)
    token = _admin_token_for_store(admin.id, store_basic.id)

    response = await client.get(
        "/api/v1/products/export-csv",
        headers={"Authorization": f"Bearer {token}", "X-Store-ID": str(store_basic.id)},
    )
    assert response.status_code == 403
