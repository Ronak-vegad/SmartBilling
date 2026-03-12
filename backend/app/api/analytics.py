"""Analytics API endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_db
from app.services.analytics_service import analytics_service
from app.schemas.analytics import (
    OverviewStats, MonthlyTrend, CategoryBreakdown,
    TopItem, StoreFrequency, SpendingAnomaly, PurchasePrediction,
    BudgetSetting, BudgetStatus
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

# In-memory budget settings (in production, store in DB)
_budget_settings = BudgetSetting()


@router.get("/overview", response_model=OverviewStats)
async def get_overview(db: AsyncSession = Depends(get_db)):
    """Dashboard overview statistics."""
    data = await analytics_service.get_overview(db)
    return OverviewStats(**data)


@router.get("/trends")
async def get_trends(
    months: int = Query(12, ge=1, le=36),
    db: AsyncSession = Depends(get_db)
):
    """Monthly spending trends."""
    return await analytics_service.get_monthly_trends(db, months)


@router.get("/category-breakdown")
async def get_category_breakdown(db: AsyncSession = Depends(get_db)):
    """Category-wise spending breakdown."""
    return await analytics_service.get_category_breakdown(db)


@router.get("/top-items")
async def get_top_items(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Most frequently purchased items."""
    return await analytics_service.get_top_items(db, limit)


@router.get("/store-frequency")
async def get_store_frequency(db: AsyncSession = Depends(get_db)):
    """Store visit frequency and spending."""
    return await analytics_service.get_store_frequency(db)


@router.get("/unusual-spending")
async def get_unusual_spending(db: AsyncSession = Depends(get_db)):
    """Detect unusual spending patterns."""
    return await analytics_service.detect_unusual_spending(db)


@router.get("/predictions")
async def get_predictions(db: AsyncSession = Depends(get_db)):
    """Next purchase predictions."""
    return await analytics_service.get_predictions(db)


@router.get("/budget", response_model=BudgetSetting)
async def get_budget():
    """Get current budget settings."""
    return _budget_settings


@router.put("/budget", response_model=BudgetSetting)
async def update_budget(data: BudgetSetting):
    """Update budget settings."""
    global _budget_settings
    _budget_settings = data
    return _budget_settings


@router.get("/budget-status", response_model=BudgetStatus)
async def get_budget_status(db: AsyncSession = Depends(get_db)):
    """Get current budget status with alerts."""
    overview = await analytics_service.get_overview(db)
    spent = overview["this_month_spent"]
    budget = _budget_settings.monthly_budget

    remaining = max(0, budget - spent) if budget > 0 else 0
    pct_used = (spent / budget * 100) if budget > 0 else 0

    alerts = []
    if budget > 0:
        if pct_used >= 100:
            alerts.append(f"🚨 Budget exceeded! Spent ₹{spent:.0f} of ₹{budget:.0f}")
        elif pct_used >= _budget_settings.alert_threshold * 100:
            alerts.append(f"⚠️ {pct_used:.0f}% of monthly budget used (₹{spent:.0f} of ₹{budget:.0f})")

    return BudgetStatus(
        monthly_budget=budget,
        spent_this_month=spent,
        remaining=remaining,
        percentage_used=round(pct_used, 1),
        alerts=alerts,
    )
