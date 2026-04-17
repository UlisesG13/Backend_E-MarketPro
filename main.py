import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.exceptions import RequestValidationError
from core.config import settings
from core.logger import logger
from core.exceptions import (
    domain_exception_handler,
    validation_exception_handler,
    unhandled_exception_handler,
)
from core.database import engine
from domain.exceptions import DomainError
from api.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting E-MarketPro backend (env=%s)", settings.APP_ENV)
    yield
    logger.info("Shutting down E-MarketPro backend")
    await engine.dispose()


app = FastAPI(
    title="E-MarketPro API",
    description="Multi-tenant SaaS e-commerce platform API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logger(request: Request, call_next):
    start = time.perf_counter()
    store_id = request.headers.get("X-Store-ID", "-")
    try:
        response = await call_next(request)
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.perf_counter() - start) * 1000
        logger.error(
            "%s %s | store=%s | UNHANDLED=%s | %.1fms",
            request.method,
            request.url.path,
            store_id,
            exc,
            elapsed,
        )
        raise
    elapsed = (time.perf_counter() - start) * 1000
    logger.info(
        "%s %s | store=%s | status=%d | %.1fms",
        request.method,
        request.url.path,
        store_id,
        response.status_code,
        elapsed,
    )
    return response


# Exception handlers
app.add_exception_handler(DomainError, domain_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

# Routers
app.include_router(api_router)


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "env": settings.APP_ENV}
