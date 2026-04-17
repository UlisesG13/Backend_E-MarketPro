import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from domain.models import Admin, Plan
from core.security import hash_password, create_refresh_token, hash_token
from domain.models import RefreshToken
from datetime import datetime, timezone, timedelta

pytestmark = pytest.mark.asyncio


async def test_admin_register_success(client: AsyncClient, basic_plan: Plan):
    response = await client.post("/api/v1/auth/admin/register", json={
        "email": "newadmin@test.com",
        "password": "password123",
        "name": "New Admin",
        "store_name": "My New Store",
        "store_slug": "my-new-store",
    })
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["admin"]["email"] == "newadmin@test.com"
    assert data["store"]["slug"] == "my-new-store"


async def test_admin_login_success(client: AsyncClient, admin_user: Admin):
    response = await client.post("/api/v1/auth/admin/login", json={
        "email": "admin@test.com",
        "password": "password123",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["admin"]["email"] == "admin@test.com"


async def test_admin_login_wrong_password(client: AsyncClient, admin_user: Admin):
    response = await client.post("/api/v1/auth/admin/login", json={
        "email": "admin@test.com",
        "password": "wrongpassword",
    })
    assert response.status_code == 401


async def test_refresh_token_success(client: AsyncClient, admin_user: Admin, db: AsyncSession):
    refresh = create_refresh_token({"sub": str(admin_user.id), "role": "admin", "store_id": None})
    rt = RefreshToken(
        admin_id=admin_user.id,
        token_hash=hash_token(refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db.add(rt)
    await db.commit()

    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data


async def test_refresh_token_revoked(client: AsyncClient, admin_user: Admin, db: AsyncSession):
    refresh = create_refresh_token({"sub": str(admin_user.id), "role": "admin", "store_id": None})
    rt = RefreshToken(
        admin_id=admin_user.id,
        token_hash=hash_token(refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        is_revoked=True,
    )
    db.add(rt)
    await db.commit()

    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert response.status_code == 401


async def test_customer_register_success(client: AsyncClient):
    response = await client.post("/api/v1/auth/customer/register", json={
        "email": "customer_new@test.com",
        "password": "password123",
        "name": "New Customer",
    })
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["customer"]["email"] == "customer_new@test.com"
