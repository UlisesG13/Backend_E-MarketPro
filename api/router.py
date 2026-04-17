from fastapi import APIRouter
from api.v1.auth import router as auth_router
from api.v1.stores import router as stores_router
from api.v1.products import router as products_router
from api.v1.orders import admin_router as orders_admin_router, customer_router as customer_router
from api.v1.analytics import router as analytics_router
from api.v1.subscriptions import router as subscriptions_router
from api.v1.public_store import router as public_store_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(stores_router)
api_router.include_router(products_router)
api_router.include_router(orders_admin_router)
api_router.include_router(customer_router)
api_router.include_router(analytics_router)
api_router.include_router(subscriptions_router)
api_router.include_router(public_store_router)
