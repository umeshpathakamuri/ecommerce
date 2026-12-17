import uuid
from typing import Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import EntityNotFound, PaymentProcessingError
from app.models.order import Order, OrderStatus, PaymentStatus
from app.models.payment import Payment, PaymentMethod
from app.schemas.payment import ProcessPaymentRequest

class PaymentService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def process_payment(self, user_id: UUID, data: ProcessPaymentRequest) -> Payment:
        order = await self.session.get(Order, data.order_id)
        if not order:
            raise EntityNotFound(message="Order not found")

        if order.customer_id != user_id:
            raise PaymentProcessingError(message="Order does not belong to the authenticated user")

        if order.payment_status == PaymentStatus.SUCCESS:
            raise PaymentProcessingError(message="This order is already paid")

        if data.simulate_failure:
            payment = Payment(
                order_id=order.id,
                payment_method=data.payment_method,
                transaction_id=f"tx_fail_{uuid.uuid4().hex[:12]}",
                amount=order.total_amount,
                currency="USD",
                status=PaymentStatus.FAILED,
                gateway_response={"error": "Simulated card decline for sandbox testing"},
            )
            order.payment_status = PaymentStatus.FAILED
            self.session.add(payment)
            await self.session.commit()
            raise PaymentProcessingError(message="Payment failed: Card was declined by test gateway")

        # Successful sandbox transaction
        tx_id = f"tx_sbx_{uuid.uuid4().hex[:14]}"
        payment = Payment(
            order_id=order.id,
            payment_method=data.payment_method,
            transaction_id=tx_id,
            amount=order.total_amount,
            currency="USD",
            status=PaymentStatus.SUCCESS,
            gateway_response={
                "gateway": "ShopSphere_Sandbox",
                "status": "CAPTURED",
                "auth_code": "AUTH_998877",
                "payment_mode": data.payment_method.value,
            },
        )
        order.payment_status = PaymentStatus.SUCCESS
        if order.order_status == OrderStatus.PLACED:
            order.order_status = OrderStatus.CONFIRMED

        self.session.add(payment)
        await self.session.commit()
        await self.session.refresh(payment)
        return payment

    async def get_payment_by_order(self, order_id: UUID) -> Optional[Payment]:
        return await self.session.scalar(select(Payment).where(Payment.order_id == order_id))
