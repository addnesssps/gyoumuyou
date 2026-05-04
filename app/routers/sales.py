from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

from app.database import get_db
from app.models.models import DailySales, SaleItem, MenuItem

router = APIRouter(prefix="/api/sales", tags=["sales"])


class DailySalesCreate(BaseModel):
    sales_date: date
    customer_count: int = 0
    total_revenue: float = 0
    total_cost: float = 0
    labor_cost: float = 0
    other_cost: float = 0
    weather: str = ""
    memo: str = ""


class DailySalesUpdate(BaseModel):
    customer_count: Optional[int] = None
    total_revenue: Optional[float] = None
    total_cost: Optional[float] = None
    labor_cost: Optional[float] = None
    other_cost: Optional[float] = None
    weather: Optional[str] = None
    memo: Optional[str] = None


class SaleItemCreate(BaseModel):
    menu_item_id: int
    quantity: int = 1
    unit_price: float


@router.get("")
def list_sales(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    limit: int = Query(default=30, le=365),
    db: Session = Depends(get_db),
):
    query = db.query(DailySales)
    if start_date:
        query = query.filter(DailySales.sales_date >= start_date)
    if end_date:
        query = query.filter(DailySales.sales_date <= end_date)
    results = query.order_by(DailySales.sales_date.desc()).limit(limit).all()

    return [
        {
            "id": s.id,
            "sales_date": s.sales_date.isoformat(),
            "customer_count": s.customer_count,
            "total_revenue": s.total_revenue,
            "total_cost": s.total_cost,
            "labor_cost": s.labor_cost,
            "other_cost": s.other_cost,
            "gross_profit": s.gross_profit,
            "cost_ratio": s.cost_ratio,
            "average_spend": s.average_spend,
            "weather": s.weather,
            "memo": s.memo,
        }
        for s in results
    ]


@router.post("")
def create_sales(data: DailySalesCreate, db: Session = Depends(get_db)):
    existing = db.query(DailySales).filter(DailySales.sales_date == data.sales_date).first()
    if existing:
        raise HTTPException(status_code=400, detail="この日付の売上データは既に登録されています")

    record = DailySales(**data.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "message": "売上データを登録しました"}


@router.put("/{sales_id}")
def update_sales(sales_id: int, data: DailySalesUpdate, db: Session = Depends(get_db)):
    record = db.query(DailySales).filter(DailySales.id == sales_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="売上データが見つかりません")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return {"message": "売上データを更新しました"}


@router.delete("/{sales_id}")
def delete_sales(sales_id: int, db: Session = Depends(get_db)):
    record = db.query(DailySales).filter(DailySales.id == sales_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="売上データが見つかりません")
    db.delete(record)
    db.commit()
    return {"message": "売上データを削除しました"}


@router.get("/summary")
def sales_summary(
    period: str = Query(default="month", pattern="^(week|month|year)$"),
    db: Session = Depends(get_db),
):
    today = date.today()

    if period == "week":
        start = today - timedelta(days=today.weekday())
    elif period == "month":
        start = today.replace(day=1)
    else:
        start = today.replace(month=1, day=1)

    results = (
        db.query(
            func.sum(DailySales.total_revenue).label("revenue"),
            func.sum(DailySales.total_cost).label("cost"),
            func.sum(DailySales.labor_cost).label("labor"),
            func.sum(DailySales.customer_count).label("customers"),
            func.count(DailySales.id).label("days"),
        )
        .filter(DailySales.sales_date >= start, DailySales.sales_date <= today)
        .first()
    )

    revenue = results.revenue or 0
    cost = results.cost or 0
    labor = results.labor or 0
    customers = results.customers or 0
    days = results.days or 0

    return {
        "period": period,
        "start_date": start.isoformat(),
        "end_date": today.isoformat(),
        "total_revenue": revenue,
        "total_cost": cost,
        "total_labor_cost": labor,
        "total_customers": customers,
        "business_days": days,
        "gross_profit": revenue - cost,
        "cost_ratio": round(cost / revenue * 100, 1) if revenue > 0 else 0,
        "labor_ratio": round(labor / revenue * 100, 1) if revenue > 0 else 0,
        "avg_daily_revenue": round(revenue / days) if days > 0 else 0,
        "avg_spend_per_customer": round(revenue / customers) if customers > 0 else 0,
    }
