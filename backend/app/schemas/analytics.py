"""Pydantic schemas for Analytics."""

from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import date


class OverviewStats(BaseModel):
    total_bills: int = 0
    total_spent: float = 0.0
    total_items: int = 0
    total_stores: int = 0
    avg_bill_amount: float = 0.0
    top_category: Optional[str] = None
    this_month_spent: float = 0.0
    last_month_spent: float = 0.0
    month_over_month_change: float = 0.0


class MonthlyTrend(BaseModel):
    month: str
    total: float
    bill_count: int


class CategoryBreakdown(BaseModel):
    category: str
    total: float
    percentage: float
    bill_count: int
    color: str


class TopItem(BaseModel):
    item_name: str
    total_quantity: float
    total_spent: float
    frequency: int


class StoreFrequency(BaseModel):
    store_name: str
    visit_count: int
    total_spent: float
    last_visit: Optional[str] = None
    avg_bill: float = 0.0


class SpendingAnomaly(BaseModel):
    bill_id: int
    store_name: str
    total_amount: float
    bill_date: str
    z_score: float
    reason: str


class PurchasePrediction(BaseModel):
    item_name: str
    predicted_next_date: Optional[str] = None
    avg_interval_days: float
    avg_quantity: float
    confidence: float


class BudgetSetting(BaseModel):
    monthly_budget: float = 0.0
    category_budgets: Dict[str, float] = {}
    alert_threshold: float = 0.8  # Alert when 80% budget used


class BudgetStatus(BaseModel):
    monthly_budget: float
    spent_this_month: float
    remaining: float
    percentage_used: float
    category_status: List[dict] = []
    alerts: List[str] = []


class SearchQuery(BaseModel):
    query: str
    limit: int = 10


class SearchResult(BaseModel):
    bill_id: int
    store_name: Optional[str]
    bill_date: Optional[str]
    total_amount: float
    relevance_score: float
    matched_text: str
