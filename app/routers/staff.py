from typing import Optional
from datetime import date, time, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

from app.database import get_db
from app.models.models import Staff, Shift

router = APIRouter(prefix="/api/staff", tags=["staff"])


class StaffCreate(BaseModel):
    name: str
    role: str = "ホール"
    hourly_wage: float = 0


class StaffUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    hourly_wage: Optional[float] = None
    is_active: Optional[bool] = None


class ShiftCreate(BaseModel):
    staff_id: int
    shift_date: date
    start_time: time
    end_time: time
    break_minutes: int = 0
    memo: str = ""


@router.get("")
def list_staff(active_only: bool = True, db: Session = Depends(get_db)):
    query = db.query(Staff)
    if active_only:
        query = query.filter(Staff.is_active == True)
    staff_list = query.order_by(Staff.name).all()

    return [
        {
            "id": s.id,
            "name": s.name,
            "role": s.role,
            "hourly_wage": s.hourly_wage,
            "is_active": s.is_active,
        }
        for s in staff_list
    ]


@router.post("")
def create_staff(data: StaffCreate, db: Session = Depends(get_db)):
    member = Staff(**data.model_dump())
    db.add(member)
    db.commit()
    db.refresh(member)
    return {"id": member.id, "message": "スタッフを登録しました"}


@router.put("/{staff_id}")
def update_staff(staff_id: int, data: StaffUpdate, db: Session = Depends(get_db)):
    member = db.query(Staff).filter(Staff.id == staff_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="スタッフが見つかりません")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(member, key, value)
    db.commit()
    return {"message": "スタッフ情報を更新しました"}


@router.get("/shifts")
def list_shifts(
    target_date: Optional[date] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    staff_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Shift).join(Staff)

    if target_date:
        query = query.filter(Shift.shift_date == target_date)
    if start_date:
        query = query.filter(Shift.shift_date >= start_date)
    if end_date:
        query = query.filter(Shift.shift_date <= end_date)
    if staff_id:
        query = query.filter(Shift.staff_id == staff_id)

    shifts = query.order_by(Shift.shift_date, Shift.start_time).all()

    return [
        {
            "id": s.id,
            "staff_id": s.staff_id,
            "staff_name": s.staff.name,
            "staff_role": s.staff.role,
            "shift_date": s.shift_date.isoformat(),
            "start_time": s.start_time.isoformat(),
            "end_time": s.end_time.isoformat(),
            "break_minutes": s.break_minutes,
            "work_hours": s.work_hours,
            "labor_cost": round(s.work_hours * s.staff.hourly_wage),
            "memo": s.memo,
        }
        for s in shifts
    ]


@router.post("/shifts")
def create_shift(data: ShiftCreate, db: Session = Depends(get_db)):
    member = db.query(Staff).filter(Staff.id == data.staff_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="スタッフが見つかりません")

    shift = Shift(**data.model_dump())
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return {"id": shift.id, "message": "シフトを登録しました"}


@router.delete("/shifts/{shift_id}")
def delete_shift(shift_id: int, db: Session = Depends(get_db)):
    shift = db.query(Shift).filter(Shift.id == shift_id).first()
    if not shift:
        raise HTTPException(status_code=404, detail="シフトが見つかりません")
    db.delete(shift)
    db.commit()
    return {"message": "シフトを削除しました"}


@router.get("/labor-cost")
def labor_cost_summary(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    if not start_date:
        start_date = date.today().replace(day=1)
    if not end_date:
        end_date = date.today()

    shifts = (
        db.query(Shift)
        .join(Staff)
        .filter(Shift.shift_date >= start_date, Shift.shift_date <= end_date)
        .all()
    )

    total_hours = 0
    total_cost = 0
    by_staff = {}

    for s in shifts:
        hours = s.work_hours
        cost = round(hours * s.staff.hourly_wage)
        total_hours += hours
        total_cost += cost

        name = s.staff.name
        if name not in by_staff:
            by_staff[name] = {"hours": 0, "cost": 0, "shifts": 0}
        by_staff[name]["hours"] += hours
        by_staff[name]["cost"] += cost
        by_staff[name]["shifts"] += 1

    return {
        "period": {"start": start_date.isoformat(), "end": end_date.isoformat()},
        "total_work_hours": round(total_hours, 1),
        "total_labor_cost": total_cost,
        "by_staff": by_staff,
    }
