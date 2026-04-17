import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from infra.repositories.store_repository import StoreRepository
from ports.payment_port import PaymentPort
from domain.exceptions import NotFoundError
from core.logger import logger


class SubscriptionUseCase:
    def __init__(self, db: AsyncSession, payment: PaymentPort):
        self.store_repo = StoreRepository(db)
        self.payment = payment
        self.db = db

    async def list_plans(self) -> list:
        return await self.store_repo.get_all_plans()

    async def get_current(self, admin_id: uuid.UUID) -> dict:
        store = await self.store_repo.get_by_admin_id(admin_id)
        if not store:
            raise NotFoundError("Store not found")
        plan = store.plan
        return {
            "plan_id": plan.id,
            "plan_name": plan.name,
            "subscription_status": store.subscription_status,
            "subscription_expires_at": store.subscription_expires_at,
            "price_monthly": plan.price_monthly,
        }

    async def upgrade(self, admin_id: uuid.UUID, plan_id: str, success_url: str, cancel_url: str) -> str:
        store = await self.store_repo.get_by_admin_id(admin_id)
        if not store:
            raise NotFoundError("Store not found")

        from infra.repositories.admin_repository import AdminRepository
        admin_repo = AdminRepository(self.db)
        admin = await admin_repo.get_by_id(admin_id)

        checkout_url = await self.payment.create_subscription_session(
            plan_id=plan_id,
            admin_email=admin.email,
            success_url=success_url,
            cancel_url=cancel_url,
        )
        return checkout_url

    async def handle_webhook(self, payload: bytes, signature: str) -> None:
        event = await self.payment.verify_webhook(payload, signature)
        event_type = event.get("type")
        logger.info("Stripe webhook received: %s", event_type)

        if event_type == "checkout.session.completed":
            session = event["data"]["object"]
            metadata = session.get("metadata", {})
            store_id = metadata.get("store_id")
            plan_id = metadata.get("plan_id")
            if store_id and plan_id:
                store = await self.store_repo.get_by_id(uuid.UUID(store_id))
                if store:
                    store.plan_id = plan_id
                    store.subscription_status = "active"
                    await self.db.commit()

        elif event_type == "invoice.payment_failed":
            customer_email = event["data"]["object"].get("customer_email")
            logger.warning("Payment failed for: %s", customer_email)
