from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.models import DailySales, MenuItem, InventoryItem, Staff, Shift

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def dashboard_data(db: Session = Depends(get_db)):
    today = date.today()
    month_start = today.replace(day=1)
    week_start = today - timedelta(days=today.weekday())

    today_sales = db.query(DailySales).filter(DailySales.sales_date == today).first()

    month_data = (
        db.query(
            func.sum(DailySales.total_revenue),
            func.sum(DailySales.total_cost),
            func.sum(DailySales.labor_cost),
            func.sum(DailySales.customer_count),
            func.count(DailySales.id),
        )
        .filter(DailySales.sales_date >= month_start, DailySales.sales_date <= today)
        .first()
    )

    prev_month_start = (month_start - timedelta(days=1)).replace(day=1)
    prev_month_end = month_start - timedelta(days=1)
    prev_month_data = (
        db.query(func.sum(DailySales.total_revenue))
        .filter(
            DailySales.sales_date >= prev_month_start,
            DailySales.sales_date <= prev_month_end,
        )
        .scalar()
    )

    recent_sales = (
        db.query(DailySales)
        .filter(DailySales.sales_date <= today)
        .order_by(DailySales.sales_date.desc())
        .limit(14)
        .all()
    )

    low_stock_count = sum(1 for i in db.query(InventoryItem).all() if i.is_low_stock)
    active_menu_count = db.query(MenuItem).filter(MenuItem.is_active == True).count()
    active_staff_count = db.query(Staff).filter(Staff.is_active == True).count()

    today_shifts = (
        db.query(Shift)
        .join(Staff)
        .filter(Shift.shift_date == today)
        .order_by(Shift.start_time)
        .all()
    )

    month_revenue = month_data[0] or 0
    month_cost = month_data[1] or 0
    month_labor = month_data[2] or 0
    month_customers = month_data[3] or 0
    month_days = month_data[4] or 0

    prev_revenue = prev_month_data or 0
    month_growth = 0
    if prev_revenue > 0:
        month_growth = round((month_revenue - prev_revenue) / prev_revenue * 100, 1)

    return {
        "today": {
            "date": today.isoformat(),
            "revenue": today_sales.total_revenue if today_sales else 0,
            "customers": today_sales.customer_count if today_sales else 0,
            "cost_ratio": today_sales.cost_ratio if today_sales else 0,
            "average_spend": today_sales.average_spend if today_sales else 0,
        },
        "month": {
            "revenue": month_revenue,
            "cost": month_cost,
            "labor_cost": month_labor,
            "customers": month_customers,
            "business_days": month_days,
            "cost_ratio": round(month_cost / month_revenue * 100, 1) if month_revenue > 0 else 0,
            "labor_ratio": round(month_labor / month_revenue * 100, 1) if month_revenue > 0 else 0,
            "avg_daily_revenue": round(month_revenue / month_days) if month_days > 0 else 0,
            "growth_vs_prev_month": month_growth,
        },
        "recent_sales": [
            {
                "date": s.sales_date.isoformat(),
                "revenue": s.total_revenue,
                "customers": s.customer_count,
                "cost_ratio": s.cost_ratio,
            }
            for s in reversed(recent_sales)
        ],
        "alerts": {
            "low_stock_count": low_stock_count,
        },
        "counts": {
            "active_menu": active_menu_count,
            "active_staff": active_staff_count,
        },
        "today_shifts": [
            {
                "staff_name": s.staff.name,
                "role": s.staff.role,
                "start_time": s.start_time.isoformat(),
                "end_time": s.end_time.isoformat(),
            }
            for s in today_shifts
        ],
    }
