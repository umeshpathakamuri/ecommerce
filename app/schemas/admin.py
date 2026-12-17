from typing import Any, Dict, List
from pydantic import BaseModel

class AdminDashboardStats(BaseModel):
    total_users: int
    total_customers: int
    total_sellers: int
    total_products: int
    total_orders: int
    total_revenue: float
    pending_orders: int
    delivered_orders: int
    low_stock_items: int

class SellerDashboardStats(BaseModel):
    total_products: int
    total_orders: int
    total_sales: float
    low_stock_variants: int

class LowStockItem(BaseModel):
    variant_id: str
    product_title: str
    variant_title: str
    sku: str
    stock_quantity: int
