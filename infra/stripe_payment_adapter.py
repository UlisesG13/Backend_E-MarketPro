import stripe
from ports.payment_port import PaymentPort
from core.config import settings
from core.logger import logger

stripe.api_key = settings.STRIPE_SECRET_KEY


class StripePaymentAdapter(PaymentPort):

    async def create_connect_account(self, admin_email: str, store_name: str) -> str:
        logger.info("Stripe: creating Connect account for %s store=%s", admin_email, store_name)
        account = stripe.Account.create(
            type="express",
            email=admin_email,
            business_profile={"name": store_name},
            capabilities={
                "card_payments": {"requested": True},
                "transfers": {"requested": True},
            },
        )
        logger.info("Stripe: Connect account created id=%s", account.id)
        return account.id

    async def create_onboarding_link(self, account_id: str, store_id: str) -> str:
        logger.info("Stripe: creating onboarding link for account=%s", account_id)
        link = stripe.AccountLink.create(
            account=account_id,
            refresh_url=f"{settings.FRONTEND_URL}/settings?stripe=refresh",
            return_url=f"{settings.FRONTEND_URL}/settings?stripe=success&store_id={store_id}",
            type="account_onboarding",
        )
        logger.info("Stripe: onboarding link created for account=%s", account_id)
        return link.url

    async def get_account_status(self, account_id: str) -> dict:
        logger.info("Stripe: fetching account status id=%s", account_id)
        account = stripe.Account.retrieve(account_id)
        return {
            "charges_enabled": account.charges_enabled,
            "payouts_enabled": account.payouts_enabled,
            "details_submitted": account.details_submitted,
        }

    async def create_checkout_session(
        self,
        order_data: dict,
        commission_cents: int,
        connected_account_id: str,
    ) -> str:
        logger.info(
            "Stripe: creating checkout session order_id=%s commission_cents=%d connected=%s",
            order_data.get("order_id"),
            commission_cents,
            connected_account_id,
        )
        line_items = [
            {
                "price_data": {
                    "currency": "mxn",
                    "product_data": {"name": item["product_name"]},
                    "unit_amount": int(float(item["unit_price"]) * 100),
                },
                "quantity": item["quantity"],
            }
            for item in order_data.get("items", [])
        ]
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=line_items,
            mode="payment",
            success_url=f"{settings.FRONTEND_URL}/order-success?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{settings.FRONTEND_URL}/cart",
            payment_intent_data={
                "application_fee_amount": commission_cents,
                "transfer_data": {"destination": connected_account_id},
            },
            metadata={
                "order_id": str(order_data.get("order_id", "")),
                "store_id": str(order_data.get("store_id", "")),
            },
        )
        logger.info("Stripe: checkout session created id=%s url=%s", session.id, session.url)
        return session.url

    async def create_subscription_session(
        self,
        plan_id: str,
        admin_email: str,
        success_url: str = "",
        cancel_url: str = "",
        store_id: str = "",
    ) -> str:
        price_map = {
            "pro": settings.STRIPE_PRO_PRICE_ID,
            "enterprise": settings.STRIPE_ENTERPRISE_PRICE_ID,
        }
        price_id = price_map.get(plan_id)
        if not price_id:
            raise ValueError(f"No Stripe price configured for plan: {plan_id}")

        logger.info("Stripe: creating subscription session email=%s plan=%s", admin_email, plan_id)
        session = stripe.checkout.Session.create(
            customer_email=admin_email,
            payment_method_types=["card"],
            line_items=[{"price": price_id, "quantity": 1}],
            mode="subscription",
            success_url=success_url or f"{settings.FRONTEND_URL}/dashboard?subscription=success",
            cancel_url=cancel_url or f"{settings.FRONTEND_URL}/planes",
            metadata={"store_id": store_id, "plan_id": plan_id},
        )
        logger.info("Stripe: subscription session created id=%s", session.id)
        return session.url

    async def verify_webhook(self, payload: bytes, signature: str) -> dict:
        logger.info("Stripe: verifying webhook signature")
        event = stripe.Webhook.construct_event(
            payload, signature, settings.STRIPE_WEBHOOK_SECRET
        )
        logger.info("Stripe: webhook verified type=%s id=%s", event["type"], event["id"])
        return dict(event)
