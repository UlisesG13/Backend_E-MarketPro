from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from domain.exceptions import (
    NotFoundError,
    UnauthorizedError,
    ForbiddenError,
    ConflictError,
    PlanLimitExceededError,
    FeatureNotAvailableError,
    DomainError,
)
from core.logger import logger
import traceback


async def domain_exception_handler(request: Request, exc: DomainError) -> JSONResponse:
    status_map = {
        NotFoundError: 404,
        UnauthorizedError: 401,
        ForbiddenError: 403,
        ConflictError: 409,
        PlanLimitExceededError: 422,
        FeatureNotAvailableError: 403,
    }
    status_code = status_map.get(type(exc), 400)
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "body": exc.body},
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled exception: %s\n%s", exc, traceback.format_exc())
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
