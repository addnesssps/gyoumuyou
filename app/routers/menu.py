from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.models import MenuItem, MenuCategory

router = APIRouter(prefix="/api/menu", tags=["menu"])


class MenuItemCreate(BaseModel):
    name: str
    category: MenuCategory = MenuCategory.FOOD
    selling_price: float
    cost_price: float = 0
    description: str = ""


class MenuItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[MenuCategory] = None
    selling_price: Optional[float] = None
    cost_price: Optional[float] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


@router.get("")
def list_menu_items(
    category: Optional[MenuCategory] = None,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    query = db.query(MenuItem)
    if category:
        query = query.filter(MenuItem.category == category)
    if active_only:
        query = query.filter(MenuItem.is_active == True)
    items = query.order_by(MenuItem.category, MenuItem.name).all()

    return [
        {
            "id": i.id,
            "name": i.name,
            "category": i.category.value,
            "selling_price": i.selling_price,
            "cost_price": i.cost_price,
            "cost_ratio": i.cost_ratio,
            "description": i.description,
            "is_active": i.is_active,
        }
        for i in items
    ]


@router.post("")
def create_menu_item(data: MenuItemCreate, db: Session = Depends(get_db)):
    item = MenuItem(**data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "message": "メニューを登録しました"}


@router.put("/{item_id}")
def update_menu_item(item_id: int, data: MenuItemUpdate, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="メニューが見つかりません")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    db.commit()
    return {"message": "メニューを更新しました"}


@router.delete("/{item_id}")
def delete_menu_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="メニューが見つかりません")
    item.is_active = False
    db.commit()
    return {"message": "メニューを非表示にしました"}


@router.get("/cost-analysis")
def cost_analysis(db: Session = Depends(get_db)):
    items = db.query(MenuItem).filter(MenuItem.is_active == True).all()

    by_category = {}
    for item in items:
        cat = item.category.value
        if cat not in by_category:
            by_category[cat] = {"count": 0, "avg_cost_ratio": 0, "items": []}
        by_category[cat]["count"] += 1
        by_category[cat]["items"].append({
            "name": item.name,
            "selling_price": item.selling_price,
            "cost_price": item.cost_price,
            "cost_ratio": item.cost_ratio,
        })

    for cat in by_category:
        ratios = [i["cost_ratio"] for i in by_category[cat]["items"]]
        by_category[cat]["avg_cost_ratio"] = round(sum(ratios) / len(ratios), 1) if ratios else 0

    high_cost = [
        {"name": i.name, "cost_ratio": i.cost_ratio, "selling_price": i.selling_price}
        for i in items if i.cost_ratio > 35
    ]

    return {
        "total_items": len(items),
        "by_category": by_category,
        "high_cost_items": sorted(high_cost, key=lambda x: x["cost_ratio"], reverse=True),
    }
