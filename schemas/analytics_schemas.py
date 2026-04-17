from pydantic import BaseModel
from typing import List, Optional
from decimal import Decimal


class DailySales(BaseModel):
    date: str
    revenue: Decimal
    orders: int


class TopProduct(BaseModel):
    product_id: str
    product_name: str
    total_sold: int
    total_revenue: Decimal


class DashboardResponse(BaseModel):
    sales_last_7_days: List[DailySales]
    top_5_products: List[TopProduct]
    total_revenue_month: Decimal
    total_orders_month: int


class CategorySales(BaseModel):
    category: str
    revenue: Decimal
    orders: int


class FinancialReportResponse(BaseModel):
    total_revenue: Decimal
    total_commissions: Decimal
    net_revenue: Decimal
    sales_by_category: List[CategorySales]
    daily_evolution: List[DailySales]


class OrderStatusDistribution(BaseModel):
    status: str
    count: int
    percentage: float


class OrdersByStatusResponse(BaseModel):
    distribution: List[OrderStatusDistribution]
    total: int
