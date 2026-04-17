from abc import ABC, abstractmethod


class PaymentPort(ABC):
    @abstractmethod
    async def create_connect_account(self, admin_email: str, store_name: str) -> str:
        """Create Stripe Express account for a seller. Returns account_id."""
        ...

    @abstractmethod
    async def create_onboarding_link(self, account_id: str, store_id: str) -> str:
        """Generate Stripe onboarding URL for the seller to complete KYC."""
        ...

    @abstractmethod
    async def get_account_status(self, account_id: str) -> dict:
        """Return charges_enabled, payouts_enabled, details_submitted."""
        ...

    @abstractmethod
    async def create_checkout_session(
        self,
        order_data: dict,
        commission_cents: int,
        connected_account_id: str,
    ) -> str:
        """Create Checkout Session with platform fee. Returns URL."""
        ...

    @abstractmethod
    async def create_subscription_session(
        self,
        plan_id: str,
        admin_email: str,
        success_url: str,
        cancel_url: str,
        store_id: str,
    ) -> str:
        """Create Checkout Session for SaaS subscription. Returns URL."""
        ...

    @abstractmethod
    async def verify_webhook(self, payload: bytes, signature: str) -> dict:
        """Verify Stripe webhook signature and return parsed event."""
        ...
