from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.order import PaymentStatus
from app.models.payment import PaymentMethod

class ProcessPaymentRequest(BaseModel):
    order_id: UUID
    payment_method: PaymentMethod = PaymentMethod.MOCK_CARD
    card_number_mock: Optional[str] = Field(None, description="Mock card number for sandbox testing")
    cvv_mock: Optional[str] = None
    simulate_failure: bool = False

class PaymentResponse(BaseModel):
    id: UUID
    order_id: UUID
    payment_method: PaymentMethod
    transaction_id: str
    amount: float
    currency: str
    status: PaymentStatus
    gateway_response: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
