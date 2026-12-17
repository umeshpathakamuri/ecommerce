from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order, OrderItem, OrderStatus, PaymentStatus
from app.models.product import Product, ProductVariant
from app.models.user import User, UserRole
from app.schemas.admin import AdminDashboardStats, LowStockItem, SellerDashboardStats

class AdminService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_admin_stats(self) -> AdminDashboardStats:
        total_users = (await self.session.scalar(select(func.count(User.id)))) or 0
        total_customers = (
            await self.session.scalar(select(func.count(User.id)).where(User.role == UserRole.CUSTOMER))
        ) or 0
        total_sellers = (
            await self.session.scalar(select(func.count(User.id)).where(User.role == UserRole.SELLER))
        ) or 0
        total_products = (await self.session.scalar(select(func.count(Product.id)))) or 0
        total_orders = (await self.session.scalar(select(func.count(Order.id)))) or 0

        # Revenue from successful payments
        rev_stmt = select(func.sum(Order.total_amount)).where(Order.payment_status == PaymentStatus.SUCCESS)
        total_revenue = (await self.session.scalar(rev_stmt)) or 0.0

        pending_orders = (
            await self.session.scalar(
                select(func.count(Order.id)).where(
                    Order.order_status.in_([OrderStatus.PLACED, OrderStatus.CONFIRMED, OrderStatus.PACKED])
                )
            )
        ) or 0

        delivered_orders = (
            await self.session.scalar(
                select(func.count(Order.id)).where(Order.order_status == OrderStatus.DELIVERED)
            )
        ) or 0

        low_stock = (
            await self.session.scalar(
                select(func.count(ProductVariant.id)).where(ProductVariant.stock_quantity <= 5)
            )
        ) or 0

        return AdminDashboardStats(
            total_users=total_users,
            total_customers=total_customers,
            total_sellers=total_sellers,
            total_products=total_products,
            total_orders=total_orders,
            total_revenue=round(float(total_revenue), 2),
            pending_orders=pending_orders,
            delivered_orders=delivered_orders,
            low_stock_items=low_stock,
        )

    async def get_seller_stats(self, seller_id: UUID) -> SellerDashboardStats:
        # Total products owned by seller
        prod_count = (
            await self.session.scalar(
                select(func.count(Product.id)).where(Product.seller_id == seller_id)
            )
        ) or 0

        # Low stock variants for seller products
        low_stock_stmt = (
            select(func.count(ProductVariant.id))
            .join(Product, Product.id == ProductVariant.product_id)
            .where(Product.seller_id == seller_id, ProductVariant.stock_quantity <= 5)
        )
        low_stock_count = (await self.session.scalar(low_stock_stmt)) or 0

        # Sales volume
        sales_stmt = (
            select(func.sum(OrderItem.subtotal), func.count(func.distinct(OrderItem.order_id)))
            .join(Product, Product.id == OrderItem.product_id)
            .where(Product.seller_id == seller_id)
        )
        sales_res, orders_res = (await self.session.execute(sales_stmt)).one()

        return SellerDashboardStats(
            total_products=prod_count,
            total_orders=int(orders_res or 0),
            total_sales=round(float(sales_res or 0.0), 2),
            low_stock_variants=low_stock_count,
        )
