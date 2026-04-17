class DomainError(Exception):
    pass


class NotFoundError(DomainError):
    pass


class UnauthorizedError(DomainError):
    pass


class ForbiddenError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class PlanLimitExceededError(DomainError):
    pass


class FeatureNotAvailableError(DomainError):
    pass


class PaymentError(DomainError):
    pass


class StorageUploadError(DomainError):
    pass


class StorePaymentsNotConfiguredError(DomainError):
    pass
