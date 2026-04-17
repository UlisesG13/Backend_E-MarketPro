import pytest
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from domain.models import Store, Product, Order, OrderItem, Customer
from infra.repositories.order_repository import OrderRepository
from infra.repositories.store_repository import StoreRepository

pytestmark = pytest.mark.asyncio


async def _create_order(db, store: Store, customer: Customer, subtotal: Decimal) -> Order:
    plan = store.plan
    commission = (subtotal * plan.payment_commission_percent / 100) + plan.payment_commission_fixed

    repo = OrderRepository(db)
    order = await repo.create(
        store_id=store.id,
        customer_id=customer.id,
        customer_email=customer.email,
        customer_name=customer.name,
        subtotal=subtotal,
        commission=commission,
        total=subtotal,
        shipping_address={"street": "123 Main St", "city": "Springfield", "state": "IL", "zip_code": "62701", "recipient": "Test", "phone": "555-1234"},
        notes=None,
        items_data=[],
    )
    await db.commit()
    return order


async def test_commission_calculated_correctly_basic_plan(
    db: AsyncSession, store_basic: Store, customer_user: Customer
):
    subtotal = Decimal("100.00")
    order = await _create_order(db, store_basic, customer_user, subtotal)
    # basic: 5% + 0.30 = 5.30
    expected_commission = Decimal("5.30")
    assert order.platform_commission == expected_commission


async def test_commission_calculated_correctly_pro_plan(
    db: AsyncSession, store_pro: Store, customer_user: Customer
):
    await db.refresh(store_pro, attribute_names=["plan"])
    subtotal = Decimal("200.00")
    order = await _create_order(db, store_pro, customer_user, subtotal)
    # pro: 3% + 0.25 = 6.25
    expected_commission = Decimal("6.25")
    assert order.platform_commission == expected_commission


async def test_order_items_snapshot_price(db: AsyncSession, store_basic: Store, customer_user: Customer):
    product = Product(
        store_id=store_basic.id,
        name="Snapshot Product",
        price=Decimal("49.99"),
        status="active",
        stock=10,
    )
    db.add(product)
    await db.flush()

    repo = OrderRepository(db)
    order = await repo.create(
        store_id=store_basic.id,
        customer_id=customer_user.id,
        customer_email=customer_user.email,
        customer_name=customer_user.name,
        subtotal=Decimal("49.99"),
        commission=Decimal("2.80"),
        total=Decimal("49.99"),
        shipping_address={"street": "1 Test Ave", "city": "City", "state": "ST", "zip_code": "00000", "recipient": "T", "phone": "555"},
        notes=None,
        items_data=[{
            "product_id": product.id,
            "product_name": product.name,
            "product_image": None,
            "unit_price": Decimal("49.99"),
            "quantity": 1,
            "subtotal": Decimal("49.99"),
        }],
    )
    await db.commit()

    # Change price — items snapshot should be unaffected
    product.price = Decimal("99.99")
    await db.commit()

    await db.refresh(order)
    assert len(order.items) == 1
    assert order.items[0].unit_price == Decimal("49.99")


async def test_customer_sees_only_own_orders(db: AsyncSession, store_basic: Store, customer_user: Customer):
    other_customer = Customer(
        email="other@test.com",
        hashed_password="hashed",
        name="Other",
    )
    db.add(other_customer)
    await db.flush()

    await _create_order(db, store_basic, customer_user, Decimal("50.00"))
    await _create_order(db, store_basic, other_customer, Decimal("75.00"))

    repo = OrderRepository(db)
    orders, total = await repo.list_by_customer(customer_user.id, page=1, limit=20)
    assert all(o.customer_id == customer_user.id for o in orders)
    assert total == 1
