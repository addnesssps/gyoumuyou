from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.models import InventoryItem, InventoryCategory, StockLog, StockLogType

router = APIRouter(prefix="/api/inventory", tags=["inventory"])


class InventoryCreate(BaseModel):
    name: str
    category: InventoryCategory = InventoryCategory.OTHER
    unit: str = "個"
    current_stock: float = 0
    min_stock: float = 0
    cost_per_unit: float = 0
    supplier_name: str = ""


class InventoryUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[InventoryCategory] = None
    unit: Optional[str] = None
    min_stock: Optional[float] = None
    cost_per_unit: Optional[float] = None
    supplier_name: Optional[str] = None


class StockAdjust(BaseModel):
    log_type: StockLogType
    quantity: float
    note: str = ""


@router.get("")
def list_inventory(
    category: Optional[InventoryCategory] = None,
    low_stock_only: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(InventoryItem)
    if category:
        query = query.filter(InventoryItem.category == category)
    items = query.order_by(InventoryItem.category, InventoryItem.name).all()

    result = []
    for i in items:
        if low_stock_only and not i.is_low_stock:
            continue
        result.append({
            "id": i.id,
            "name": i.name,
            "category": i.category.value,
            "unit": i.unit,
            "current_stock": i.current_stock,
            "min_stock": i.min_stock,
            "cost_per_unit": i.cost_per_unit,
            "supplier_name": i.supplier_name,
            "is_low_stock": i.is_low_stock,
        })
    return result


@router.post("")
def create_inventory(data: InventoryCreate, db: Session = Depends(get_db)):
    item = InventoryItem(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "message": "在庫品目を登録しました"}


@router.put("/{item_id}")
def update_inventory(item_id: int, data: InventoryUpdate, db: Session = Depends(get_db)):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="在庫品目が見つかりません")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    return {"message": "在庫品目を更新しました"}


@router.post("/{item_id}/stock")
def adjust_stock(item_id: int, data: StockAdjust, db: Session = Depends(get_db)):
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="在庫品目が見つかりません")

    if data.log_type == StockLogType.IN:
        item.current_stock += data.quantity
    elif data.log_type in (StockLogType.OUT, StockLogType.WASTE):
        item.current_stock = max(0, item.current_stock - data.quantity)
    elif data.log_type == StockLogType.ADJUST:
        item.current_stock = data.quantity

    log = StockLog(
        inventory_item_id=item_id,
        log_type=data.log_type,
        quantity=data.quantity,
        note=data.note,
    )
    db.add(log)
    db.commit()

    return {
        "message": "在庫を更新しました",
        "current_stock": item.current_stock,
        "is_low_stock": item.is_low_stock,
    }


@router.get("/{item_id}/logs")
def stock_logs(item_id: int, limit: int = 50, db: Session = Depends(get_db)):
    logs = (
        db.query(StockLog)
        .filter(StockLog.inventory_item_id == item_id)
        .order_by(StockLog.logged_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": l.id,
            "log_type": l.log_type.value,
            "quantity": l.quantity,
            "note": l.note,
            "logged_at": l.logged_at.isoformat(),
        }
        for l in logs
    ]


@router.get("/alerts")
def low_stock_alerts(db: Session = Depends(get_db)):
    items = db.query(InventoryItem).all()
    alerts = [
        {
            "id": i.id,
            "name": i.name,
            "category": i.category.value,
            "current_stock": i.current_stock,
            "min_stock": i.min_stock,
            "unit": i.unit,
            "supplier_name": i.supplier_name,
        }
        for i in items if i.is_low_stock
    ]
    return {"alert_count": len(alerts), "items": alerts}
