"""Analytics service — spending insights, trends, anomaly detection, and predictions."""

import logging
from datetime import date, datetime, timedelta
from typing import Optional, List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract, desc, case
from app.models.bill import Bill, BillItem
from app.models.category import Category
from app.models.store import Store

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Provides deep analytics over bill data."""

    async def get_overview(self, db: AsyncSession) -> dict:
        """Dashboard overview statistics."""
        now = datetime.now()
        first_of_month = date(now.year, now.month, 1)
        if now.month == 1:
            first_of_last_month = date(now.year - 1, 12, 1)
        else:
            first_of_last_month = date(now.year, now.month - 1, 1)

        # Total stats
        total_result = await db.execute(
            select(
                func.count(Bill.id),
                func.coalesce(func.sum(Bill.total_amount), 0),
                func.coalesce(func.avg(Bill.total_amount), 0),
            )
        )
        total_bills, total_spent, avg_bill = total_result.one()

        # Total items
        items_result = await db.execute(select(func.count(BillItem.id)))
        total_items = items_result.scalar() or 0

        # Total stores
        stores_result = await db.execute(select(func.count(Store.id)))
        total_stores = stores_result.scalar() or 0

        # This month
        this_month_result = await db.execute(
            select(func.coalesce(func.sum(Bill.total_amount), 0))
            .where(Bill.bill_date >= first_of_month)
        )
        this_month_spent = float(this_month_result.scalar() or 0)

        # Last month
        last_month_result = await db.execute(
            select(func.coalesce(func.sum(Bill.total_amount), 0))
            .where(Bill.bill_date >= first_of_last_month)
            .where(Bill.bill_date < first_of_month)
        )
        last_month_spent = float(last_month_result.scalar() or 0)

        # Month over month change
        mom_change = 0.0
        if last_month_spent > 0:
            mom_change = ((this_month_spent - last_month_spent) / last_month_spent) * 100

        # Top category
        top_cat_result = await db.execute(
            select(Category.name, func.sum(Bill.total_amount).label("total"))
            .join(Bill, Bill.category_id == Category.id)
            .group_by(Category.name)
            .order_by(desc("total"))
            .limit(1)
        )
        top_cat_row = top_cat_result.first()
        top_category = top_cat_row[0] if top_cat_row else None

        return {
            "total_bills": total_bills,
            "total_spent": float(total_spent),
            "total_items": total_items,
            "total_stores": total_stores,
            "avg_bill_amount": round(float(avg_bill), 2),
            "top_category": top_category,
            "this_month_spent": this_month_spent,
            "last_month_spent": last_month_spent,
            "month_over_month_change": round(mom_change, 1),
        }

    async def get_monthly_trends(self, db: AsyncSession, months: int = 12) -> List[dict]:
        """Monthly spending trends for the last N months."""
        cutoff = date.today() - timedelta(days=months * 30)

        result = await db.execute(
            select(
                func.to_char(Bill.bill_date, 'YYYY-MM').label("month"),
                func.sum(Bill.total_amount).label("total"),
                func.count(Bill.id).label("bill_count")
            )
            .where(Bill.bill_date >= cutoff)
            .group_by(func.to_char(Bill.bill_date, 'YYYY-MM'))
            .order_by(func.to_char(Bill.bill_date, 'YYYY-MM'))
        )

        return [
            {"month": row.month, "total": float(row.total), "bill_count": row.bill_count}
            for row in result.all()
        ]

    async def get_category_breakdown(self, db: AsyncSession) -> List[dict]:
        """Category-wise spending breakdown."""
        result = await db.execute(
            select(
                Category.name,
                Category.color,
                func.sum(Bill.total_amount).label("total"),
                func.count(Bill.id).label("bill_count")
            )
            .join(Bill, Bill.category_id == Category.id)
            .group_by(Category.name, Category.color)
            .order_by(desc("total"))
        )

        rows = result.all()
        grand_total = sum(float(r.total) for r in rows) if rows else 1

        return [
            {
                "category": row.name,
                "total": float(row.total),
                "percentage": round(float(row.total) / grand_total * 100, 1),
                "bill_count": row.bill_count,
                "color": row.color or "#6366f1",
            }
            for row in rows
        ]

    async def get_top_items(self, db: AsyncSession, limit: int = 20) -> List[dict]:
        """Top purchased items by frequency and total spending."""
        result = await db.execute(
            select(
                func.lower(BillItem.item_name).label("item_name"),
                func.sum(BillItem.quantity).label("total_quantity"),
                func.sum(BillItem.total_price).label("total_spent"),
                func.count(BillItem.id).label("frequency"),
            )
            .group_by(func.lower(BillItem.item_name))
            .order_by(desc("frequency"))
            .limit(limit)
        )

        return [
            {
                "item_name": row.item_name,
                "total_quantity": float(row.total_quantity or 0),
                "total_spent": float(row.total_spent or 0),
                "frequency": row.frequency,
            }
            for row in result.all()
        ]

    async def get_store_frequency(self, db: AsyncSession) -> List[dict]:
        """Store visit frequency and spending."""
        result = await db.execute(
            select(
                Bill.store_name,
                func.count(Bill.id).label("visit_count"),
                func.sum(Bill.total_amount).label("total_spent"),
                func.max(Bill.bill_date).label("last_visit"),
                func.avg(Bill.total_amount).label("avg_bill"),
            )
            .where(Bill.store_name.isnot(None))
            .group_by(Bill.store_name)
            .order_by(desc("visit_count"))
        )

        return [
            {
                "store_name": row.store_name,
                "visit_count": row.visit_count,
                "total_spent": float(row.total_spent or 0),
                "last_visit": str(row.last_visit) if row.last_visit else None,
                "avg_bill": round(float(row.avg_bill or 0), 2),
            }
            for row in result.all()
        ]

    async def detect_unusual_spending(self, db: AsyncSession) -> List[dict]:
        """Detect unusual spending using z-score analysis."""
        # Get all bill amounts
        result = await db.execute(
            select(Bill.id, Bill.store_name, Bill.total_amount, Bill.bill_date)
            .where(Bill.total_amount > 0)
            .order_by(desc(Bill.bill_date))
        )
        bills = result.all()

        if len(bills) < 3:
            return []

        amounts = [float(b.total_amount) for b in bills]
        mean_amount = sum(amounts) / len(amounts)
        variance = sum((a - mean_amount) ** 2 for a in amounts) / len(amounts)
        std_dev = variance ** 0.5

        if std_dev == 0:
            return []

        anomalies = []
        for bill in bills:
            z_score = (float(bill.total_amount) - mean_amount) / std_dev
            if abs(z_score) > 2.0:
                reason = "Unusually high" if z_score > 0 else "Unusually low"
                anomalies.append({
                    "bill_id": bill.id,
                    "store_name": bill.store_name or "Unknown",
                    "total_amount": float(bill.total_amount),
                    "bill_date": str(bill.bill_date) if bill.bill_date else None,
                    "z_score": round(z_score, 2),
                    "reason": f"{reason} spending (z-score: {z_score:.2f})",
                })

        return anomalies[:10]

    async def get_predictions(self, db: AsyncSession) -> List[dict]:
        """
        Basic purchase prediction using average purchase intervals.
        Predicts when items are likely to be purchased next.
        """
        # Get items purchased more than once
        result = await db.execute(
            select(
                func.lower(BillItem.item_name).label("item_name"),
                func.count(BillItem.id).label("count"),
                func.avg(BillItem.quantity).label("avg_qty"),
            )
            .group_by(func.lower(BillItem.item_name))
            .having(func.count(BillItem.id) >= 2)
            .order_by(desc("count"))
            .limit(10)
        )
        frequent_items = result.all()

        predictions = []
        for item_row in frequent_items:
            # Get purchase dates for this item
            dates_result = await db.execute(
                select(Bill.bill_date)
                .join(BillItem, BillItem.bill_id == Bill.id)
                .where(func.lower(BillItem.item_name) == item_row.item_name)
                .where(Bill.bill_date.isnot(None))
                .order_by(Bill.bill_date)
            )
            dates = [row[0] for row in dates_result.all() if row[0]]

            if len(dates) < 2:
                continue

            # Calculate average interval
            intervals = []
            for i in range(1, len(dates)):
                delta = (dates[i] - dates[i - 1]).days
                if delta > 0:
                    intervals.append(delta)

            if not intervals:
                continue

            avg_interval = sum(intervals) / len(intervals)
            last_purchase = dates[-1]
            predicted_next = last_purchase + timedelta(days=int(avg_interval))

            # Simple confidence based on consistency
            if len(intervals) > 1:
                interval_variance = sum(
                    (i - avg_interval) ** 2 for i in intervals
                ) / len(intervals)
                confidence = max(0.1, min(1.0, 1.0 - (interval_variance ** 0.5) / avg_interval))
            else:
                confidence = 0.5

            predictions.append({
                "item_name": item_row.item_name,
                "predicted_next_date": str(predicted_next),
                "avg_interval_days": round(avg_interval, 1),
                "avg_quantity": round(float(item_row.avg_qty or 0), 2),
                "confidence": round(confidence, 2),
            })

        return predictions


analytics_service = AnalyticsService()
