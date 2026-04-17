import ssl
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from typing import AsyncGenerator
from core.config import settings
from core.logger import logger

# SSL context para Supabase — no verifica cert (Supabase pooler usa cert autofirmado)
_ssl_ctx = ssl.create_default_context()
_ssl_ctx.check_hostname = False
_ssl_ctx.verify_mode = ssl.CERT_NONE

# Engine principal — usa pooler de Supabase (puerto 6543)
# statement_cache_size=0 es OBLIGATORIO para PgBouncer
# Sin esto ocurre: "prepared statement already exists"
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=300,
    connect_args={
        "ssl": _ssl_ctx,
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
    },
    echo=(settings.APP_ENV == "development"),
)

# Engine directo — SOLO para Alembic (puerto 5432)
# Nunca usar este engine en endpoints de la app
direct_engine = create_async_engine(
    settings.DATABASE_DIRECT_URL,
    connect_args={
        "ssl": _ssl_ctx,
        "statement_cache_size": 0,
        "prepared_statement_cache_size": 0,
    },
)

AsyncSessionFactory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error("[DB] Rollback ejecutado: %s: %s", type(e).__name__, e)
            raise
