"""Fix: create ENUM types and alter columns

Revision ID: 0002
Revises: 0001
Create Date: 2026-04-17
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ─── Create ENUM types (safe — ignores if already exist) ──────────────
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE admin_role_enum AS ENUM ('admin', 'seller');
        EXCEPTION WHEN duplicate_object THEN null; END $$
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE subscription_status_enum AS ENUM ('active', 'past_due', 'canceled');
        EXCEPTION WHEN duplicate_object THEN null; END $$
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE member_role_enum AS ENUM ('manager', 'inventory');
        EXCEPTION WHEN duplicate_object THEN null; END $$
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE product_status_enum AS ENUM ('active', 'draft', 'archived');
        EXCEPTION WHEN duplicate_object THEN null; END $$
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE order_status_enum AS ENUM ('pending', 'processing', 'shipped', 'delivered', 'cancelled');
        EXCEPTION WHEN duplicate_object THEN null; END $$
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE payment_status_enum AS ENUM ('pending', 'paid', 'failed', 'refunded');
        EXCEPTION WHEN duplicate_object THEN null; END $$
    """)

    # ─── Alter existing columns to use the ENUM types ─────────────────────
    # We use raw SQL to avoid Alembic trying to drop/recreate tables.
    # ALTER COLUMN … TYPE uses USING to cast TEXT → enum.

    # admins.role
    op.execute("""
        DO $$ BEGIN
            ALTER TABLE admins
                ALTER COLUMN role TYPE admin_role_enum
                USING role::text::admin_role_enum;
        EXCEPTION WHEN others THEN null; END $$
    """)

    # stores.subscription_status
    op.execute("""
        DO $$ BEGIN
            ALTER TABLE stores
                ALTER COLUMN subscription_status TYPE subscription_status_enum
                USING subscription_status::text::subscription_status_enum;
        EXCEPTION WHEN others THEN null; END $$
    """)

    # store_members.role
    op.execute("""
        DO $$ BEGIN
            ALTER TABLE store_members
                ALTER COLUMN role TYPE member_role_enum
                USING role::text::member_role_enum;
        EXCEPTION WHEN others THEN null; END $$
    """)

    # products.status
    op.execute("""
        DO $$ BEGIN
            ALTER TABLE products
                ALTER COLUMN status TYPE product_status_enum
                USING status::text::product_status_enum;
        EXCEPTION WHEN others THEN null; END $$
    """)

    # orders.status
    op.execute("""
        DO $$ BEGIN
            ALTER TABLE orders
                ALTER COLUMN status TYPE order_status_enum
                USING status::text::order_status_enum;
        EXCEPTION WHEN others THEN null; END $$
    """)

    # orders.payment_status
    op.execute("""
        DO $$ BEGIN
            ALTER TABLE orders
                ALTER COLUMN payment_status TYPE payment_status_enum
                USING payment_status::text::payment_status_enum;
        EXCEPTION WHEN others THEN null; END $$
    """)


def downgrade() -> None:
    # Convert columns back to TEXT
    for table, column in [
        ("admins", "role"),
        ("stores", "subscription_status"),
        ("store_members", "role"),
        ("products", "status"),
        ("orders", "status"),
        ("orders", "payment_status"),
    ]:
        op.execute(
            f"ALTER TABLE {table} ALTER COLUMN {column} TYPE TEXT USING {column}::text"
        )

    op.execute("DROP TYPE IF EXISTS admin_role_enum")
    op.execute("DROP TYPE IF EXISTS subscription_status_enum")
    op.execute("DROP TYPE IF EXISTS member_role_enum")
    op.execute("DROP TYPE IF EXISTS product_status_enum")
    op.execute("DROP TYPE IF EXISTS order_status_enum")
    op.execute("DROP TYPE IF EXISTS payment_status_enum")
