from uuid import UUID
from fastapi import APIRouter, status
from app.api.dependencies import CurrentUserDep, DbDep
from app.schemas.payment import PaymentResponse, ProcessPaymentRequest
from app.services.payment import PaymentService

router = APIRouter(prefix="/payments", tags=["Payments"])

@router.post("/process", response_model=PaymentResponse, status_code=status.HTTP_200_OK)
async def process_payment(data: ProcessPaymentRequest, current_user: CurrentUserDep, db: DbDep):
    """
    Process payment via sandbox payment provider.
    Supports mock card simulation, success, and decline testing without real card storage.
    """
    service = PaymentService(db)
    return await service.process_payment(current_user.id, data)

@router.get("/{order_id}", response_model=PaymentResponse)
async def get_payment_details(order_id: UUID, current_user: CurrentUserDep, db: DbDep):
    """Retrieve transaction receipt for an order."""
    service = PaymentService(db)
    payment = await service.get_payment_by_order(order_id)
    if not payment:
        return {"message": "Payment not found"}
    return payment
