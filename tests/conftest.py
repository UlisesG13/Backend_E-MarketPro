import ssl
import uuid
import pytest_asyncio
from decimal import Decimal
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

_ssl_ctx = ssl.create_default_context()
_ssl_ctx.check_hostname = False
_ssl_ctx.verify_mode = ssl.CERT_NONE

from core.config import settings
from core.database import get_db
from core.security import hash_password, create_access_token
from domain.models import Admin, Customer, Store, Plan, Product
from main import app

# Tests hit the real Supabase DB — same engine config as production
test_engine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    connect_args={
        "ssl": _ssl_ctx,
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
    },
)

TestSessionFactory = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest_asyncio.fixture
async def db():
    async with test_engine.connect() as conn:
        trans = await conn.begin()
        async with AsyncSession(bind=conn, expire_on_commit=False) as session:
            yield session
        await trans.rollback()


@pytest_asyncio.fixture
async def client(db: AsyncSession):
    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def basic_plan(db: AsyncSession) -> Plan:
    from sqlalchemy import select
    result = await db.execute(select(Plan).where(Plan.id == "basic"))
    plan = result.scalar_one_or_none()
    if plan:
        return plan
    plan = Plan(
        id="basic", name="Básico", price_monthly=Decimal("299.00"),
        max_products=100, max_admin_users=1,
        has_advanced_analytics=False, has_custom_domain=False,
        has_csv_import_export=False, has_extended_media=False,
        payment_commission_percent=Decimal("2.9"),
        payment_commission_fixed=Decimal("5.00"),
    )
    db.add(plan)
    await db.flush()
    return plan


@pytest_asyncio.fixture
async def pro_plan(db: AsyncSession) -> Plan:
    from sqlalchemy import select
    result = await db.execute(select(Plan).where(Plan.id == "pro"))
    plan = result.scalar_one_or_none()
    if plan:
        return plan
    plan = Plan(
        id="pro", name="Pro", price_monthly=Decimal("799.00"),
        max_products=None, max_admin_users=5,
        has_advanced_analytics=True, has_custom_domain=True,
        has_csv_import_export=False, has_extended_media=False,
        payment_commission_percent=Decimal("1.9"),
        payment_commission_fixed=Decimal("3.00"),
    )
    db.add(plan)
    await db.flush()
    return plan


@pytest_asyncio.fixture
async def enterprise_plan(db: AsyncSession) -> Plan:
    from sqlalchemy import select
    result = await db.execute(select(Plan).where(Plan.id == "enterprise"))
    plan = result.scalar_one_or_none()
    if plan:
        return plan
    plan = Plan(
        id="enterprise", name="Enterprise", price_monthly=Decimal("1499.00"),
        max_products=None, max_admin_users=None,
        has_advanced_analytics=True, has_custom_domain=True,
        has_csv_import_export=True, has_extended_media=True,
        payment_commission_percent=Decimal("0.9"),
        payment_commission_fixed=Decimal("2.00"),
    )
    db.add(plan)
    await db.flush()
    return plan


@pytest_asyncio.fixture
async def admin_user(db: AsyncSession, basic_plan: Plan) -> Admin:
    admin = Admin(
        email=f"admin_{uuid.uuid4().hex[:8]}@test.com",
        hashed_password=hash_password("password123"),
        name="Test Admin",
    )
    db.add(admin)
    await db.flush()

    store = Store(
        admin_id=admin.id, plan_id="basic",
        name="Test Store", slug=f"test-store-{uuid.uuid4().hex[:6]}",
    )
    db.add(store)
    await db.flush()
    return admin


@pytest_asyncio.fixture
async def admin_token(admin_user: Admin, db: AsyncSession) -> str:
    from sqlalchemy import select
    result = await db.execute(select(Store).where(Store.admin_id == admin_user.id))
    store = result.scalar_one_or_none()
    return create_access_token({
        "sub": str(admin_user.id),
        "role": "admin",
        "store_id": str(store.id) if store else None,
    })


@pytest_asyncio.fixture
async def customer_user(db: AsyncSession) -> Customer:
    customer = Customer(
        email=f"customer_{uuid.uuid4().hex[:8]}@test.com",
        hashed_password=hash_password("password123"),
        name="Test Customer",
    )
    db.add(customer)
    await db.flush()
    return customer


@pytest_asyncio.fixture
async def customer_token(customer_user: Customer) -> str:
    return create_access_token({"sub": str(customer_user.id), "role": "customer"})


@pytest_asyncio.fixture
async def store_basic(admin_user: Admin, db: AsyncSession) -> Store:
    from sqlalchemy import select
    result = await db.execute(select(Store).where(Store.admin_id == admin_user.id))
    return result.scalar_one()


@pytest_asyncio.fixture
async def store_pro(db: AsyncSession, pro_plan: Plan) -> Store:
    admin = Admin(
        email=f"pro_{uuid.uuid4().hex[:8]}@test.com",
        hashed_password=hash_password("password123"),
        name="Pro Admin",
    )
    db.add(admin)
    await db.flush()
    store = Store(
        admin_id=admin.id, plan_id="pro",
        name="Pro Store", slug=f"pro-store-{uuid.uuid4().hex[:6]}",
    )
    db.add(store)
    await db.flush()
    return store


@pytest_asyncio.fixture
async def store_enterprise(db: AsyncSession, enterprise_plan: Plan) -> Store:
    admin = Admin(
        email=f"ent_{uuid.uuid4().hex[:8]}@test.com",
        hashed_password=hash_password("password123"),
        name="Ent Admin",
    )
    db.add(admin)
    await db.flush()
    store = Store(
        admin_id=admin.id, plan_id="enterprise",
        name="Enterprise Store", slug=f"ent-store-{uuid.uuid4().hex[:6]}",
    )
    db.add(store)
    await db.flush()
    return store


@pytest_asyncio.fixture
async def sample_products(db: AsyncSession, store_basic: Store) -> list:
    products = []
    for i in range(3):
        p = Product(
            store_id=store_basic.id, name=f"Product {i}",
            price=Decimal("9.99"), status="active", stock=100,
        )
        db.add(p)
        products.append(p)
    await db.flush()
    return products
