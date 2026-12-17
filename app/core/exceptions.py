from typing import Any, Optional
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

class ShopSphereException(Exception):
    """Base exception for ShopSphere application"""
    status_code: int = status.HTTP_400_BAD_REQUEST
    error_code: str = "BAD_REQUEST"
    message: str = "An error occurred"

    def __init__(self, message: Optional[str] = None, details: Optional[Any] = None):
        if message:
            self.message = message
        self.details = details
        super().__init__(self.message)

class EntityNotFound(ShopSphereException):
    status_code = status.HTTP_404_NOT_FOUND
    error_code = "NOT_FOUND"
    message = "Resource not found"

class BadCredentials(ShopSphereException):
    status_code = status.HTTP_401_UNAUTHORIZED
    error_code = "BAD_CREDENTIALS"
    message = "Invalid email or password"

class InvalidToken(ShopSphereException):
    status_code = status.HTTP_401_UNAUTHORIZED
    error_code = "INVALID_TOKEN"
    message = "Token is invalid, expired, or revoked"

class ForbiddenAction(ShopSphereException):
    status_code = status.HTTP_403_FORBIDDEN
    error_code = "FORBIDDEN"
    message = "You do not have permission to perform this action"

class ConflictError(ShopSphereException):
    status_code = status.HTTP_409_CONFLICT
    error_code = "CONFLICT"
    message = "Resource already exists or state conflict occurred"

class InsufficientStock(ShopSphereException):
    status_code = status.HTTP_409_CONFLICT
    error_code = "INSUFFICIENT_STOCK"
    message = "One or more items in your cart are out of stock"

class InvalidCoupon(ShopSphereException):
    status_code = status.HTTP_400_BAD_REQUEST
    error_code = "INVALID_COUPON"
    message = "Coupon is invalid or cannot be applied to this order"

class InvalidOrderStatusTransition(ShopSphereException):
    status_code = status.HTTP_400_BAD_REQUEST
    error_code = "INVALID_ORDER_TRANSITION"
    message = "Invalid status transition for this order"

class PaymentProcessingError(ShopSphereException):
    status_code = status.HTTP_402_PAYMENT_REQUIRED
    error_code = "PAYMENT_FAILED"
    message = "Payment authorization or processing failed"

# Backwards compatibility aliases for existing FastShip imports
FastShipError = ShopSphereException
ClientNotAuthorized = BadCredentials
ClientNotVerified = ForbiddenAction
NothingToUpdate = ShopSphereException
DeliveryPartnerNotAvailable = ShopSphereException
DeliveryPartnerCapacityExceeded = ShopSphereException
PasswordRequired = ShopSphereException
InvalidOTP = ShopSphereException

def add_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ShopSphereException)
    async def shopsphere_exception_handler(request: Request, exc: ShopSphereException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error": {
                    "code": exc.error_code,
                    "message": exc.message,
                    "details": exc.details,
                }
            }
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "success": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Validation failed for request input",
                    "details": exc.errors(),
                }
            }
        )
