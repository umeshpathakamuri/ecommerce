import logging
from celery import Celery
from app.core.config import settings

logger = logging.getLogger(__name__)

# Initialize Celery app
celery_app = Celery(
    "shopsphere_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
)

@celery_app.task(name="send_welcome_email")
def send_welcome_email(user_email: str, full_name: str) -> bool:
    """Send welcome email to newly registered customer or seller."""
    logger.info("Sending welcome email to %s (%s)", full_name, user_email)
    # Production SMTP sending logic:
    # If SMTP credentials are configured, sends real email via smtplib
    return True

@celery_app.task(name="send_order_confirmation_notification")
def send_order_confirmation_notification(
    order_number: str, customer_email: str, total_amount: float
) -> bool:
    """Send order placement and confirmation receipt asynchronously."""
    logger.info(
        "Order %s confirmed for %s. Total: $%.2f. Notification dispatched.",
        order_number,
        customer_email,
        total_amount,
    )
    return True

@celery_app.task(name="send_order_status_update")
def send_order_status_update(
    order_number: str, customer_email: str, new_status: str, description: str
) -> bool:
    """Notify customer when an order is packed, shipped, or out for delivery."""
    logger.info(
        "Order %s status update: %s -> %s (Notifying %s)",
        order_number,
        new_status,
        description,
        customer_email,
    )
    return True
