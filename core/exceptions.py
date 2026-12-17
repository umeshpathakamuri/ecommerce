from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import ResponseValidationError
from fastapi.responses import JSONResponse


class FastShipError(Exception):
    """Base exception for all exceptions in fastship api"""
    # status_code to be returned for this exception
    # when it is handled
    status = status.HTTP_400_BAD_REQUEST


class EntityNotFound(FastShipError):
    """Entity not found in database"""

    status = status.HTTP_404_NOT_FOUND


class ClientNotAuthorized(FastShipError):
    """Client is not authorized to perform the action"""

    status = status.HTTP_401_UNAUTHORIZED


class ClientNotVerified(FastShipError):
    """Client is not verified"""

    status = status.HTTP_401_UNAUTHORIZED


class NothingToUpdate(FastShipError):
    """No data provided to update"""


class BadCredentials(FastShipError):
    """User email or password is incorrect"""

    status = status.HTTP_401_UNAUTHORIZED


class InvalidToken(FastShipError):
    """Access token is invalid or expired"""

    status = status.HTTP_401_UNAUTHORIZED


class DeliveryPartnerNotAvailable(FastShipError):
    """Delivery partner/s do not service the destination"""

    status = status.HTTP_406_NOT_ACCEPTABLE


class DeliveryPartnerCapacityExceeded(FastShipError):
    """Delivery partner has reached their max handling capacity"""

    status = status.HTTP_406_NOT_ACCEPTABLE


class PasswordRequired(FastShipError):
    """Password is required"""

    status = status.HTTP_400_BAD_REQUEST


class InvalidOTP(FastShipError):
    """Invalid OTP code provided"""

    status = status.HTTP_400_BAD_REQUEST


class OTPExpired(FastShipError):
    """OTP code has expired. Please request a new code."""

    status = status.HTTP_400_BAD_REQUEST


class OTPAlreadyUsed(FastShipError):
    """OTP code has already been used for delivery verification"""

    status = status.HTTP_400_BAD_REQUEST


class ShipmentNotOutForDelivery(FastShipError):
    """Shipment must be in OUT_FOR_DELIVERY status before verifying delivery"""

    status = status.HTTP_400_BAD_REQUEST


class OTPTooManyAttempts(FastShipError):
    """Too many failed OTP verification attempts. Please generate a new code."""

    status = status.HTTP_429_TOO_MANY_REQUESTS



def _get_handler(status_code: int, default_detail: str):
    def handler(request: Request, exception: Exception) -> Response:
        message = getattr(exception, "detail", None) or str(exception) or default_detail
        return JSONResponse(
            status_code=status_code,
            content={"detail": message},
        )
    return handler


def add_exception_handlers(app: FastAPI):
    # Get all subclasses of our custom exceptions
    exception_classes = FastShipError.__subclasses__()

    for exception_class in exception_classes:
        app.add_exception_handler(
            exception_class,
            _get_handler(
                status_code=exception_class.status,
                default_detail=exception_class.__doc__ or "Operation failed",
            ),
        )

    try:
        from sqlalchemy.exc import DBAPIError

        @app.exception_handler(DBAPIError)
        def db_error_handler(request: Request, exc: DBAPIError):
            err_msg = str(exc)
            if "tenant" in err_msg or "ENOTFOUND" in err_msg or "not found" in err_msg:
                detail = "Database is paused or unreachable. Please unpause the project in your Supabase dashboard."
            else:
                detail = "Database connection error. Please try again shortly."
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"detail": detail},
                headers={
                    "X-Error": str(getattr(exc, "orig", exc)),
                },
            )
    except ImportError:
        pass

    @app.exception_handler(status.HTTP_500_INTERNAL_SERVER_ERROR)
    def internal_server_error_handler(request: Request, exception: Exception):
        return JSONResponse(
            content={"detail": "Something went wrong..."},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            headers={
                "X-Error": f"{exception}",
            }
        )

    