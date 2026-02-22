from datetime import date, time, datetime
from sqlalchemy import (
    Column, Integer, String, Float, Date, Time, DateTime,
    ForeignKey, Text, Boolean, Enum as SAEnum
)
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class MenuCategory(str, enum.Enum):
    FOOD = "food"
    DRINK = "drink"
    DESSERT = "dessert"
    OTHER = "other"


class MenuItem(Base):
    __tablename__ = "menu_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    category = Column(SAEnum(MenuCategory), default=MenuCategory.FOOD)
    selling_price = Column(Float, nullable=False)
    cost_price = Column(Float, nullable=False, default=0)
    description = Column(Text, default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    sale_items = relationship("SaleItem", back_populates="menu_item")
    recipe_ingredients = relationship("RecipeIngredient", back_populates="menu_item")

    @property
    def cost_ratio(self) -> float:
        if self.selling_price == 0:
            return 0
        return round(self.cost_price / self.selling_price * 100, 1)


class DailySales(Base):
    __tablename__ = "daily_sales"

    id = Column(Integer, primary_key=True, index=True)
    sales_date = Column(Date, nullable=False, unique=True, index=True)
    customer_count = Column(Integer, default=0)
    total_revenue = Column(Float, default=0)
    total_cost = Column(Float, default=0)
    labor_cost = Column(Float, default=0)
    other_cost = Column(Float, default=0)
    weather = Column(String(20), default="")
    memo = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    sale_items = relationship("SaleItem", back_populates="daily_sales")

    @property
    def gross_profit(self) -> float:
        return self.total_revenue - self.total_cost

    @property
    def cost_ratio(self) -> float:
        if self.total_revenue == 0:
            return 0
        return round(self.total_cost / self.total_revenue * 100, 1)

    @property
    def average_spend(self) -> float:
        if self.customer_count == 0:
            return 0
        return round(self.total_revenue / self.customer_count)


class SaleItem(Base):
    __tablename__ = "sale_items"

    id = Column(Integer, primary_key=True, index=True)
    daily_sales_id = Column(Integer, ForeignKey("daily_sales.id"), nullable=False)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, nullable=False)

    daily_sales = relationship("DailySales", back_populates="sale_items")
    menu_item = relationship("MenuItem", back_populates="sale_items")


class InventoryCategory(str, enum.Enum):
    MEAT = "meat"
    FISH = "fish"
    VEGETABLE = "vegetable"
    DAIRY = "dairy"
    GRAIN = "grain"
    SEASONING = "seasoning"
    BEVERAGE = "beverage"
    OTHER = "other"


class InventoryItem(Base):
    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    category = Column(SAEnum(InventoryCategory), default=InventoryCategory.OTHER)
    unit = Column(String(20), nullable=False, default="個")
    current_stock = Column(Float, default=0)
    min_stock = Column(Float, default=0)
    cost_per_unit = Column(Float, default=0)
    supplier_name = Column(String(100), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    recipe_ingredients = relationship("RecipeIngredient", back_populates="inventory_item")
    stock_logs = relationship("StockLog", back_populates="inventory_item")

    @property
    def is_low_stock(self) -> bool:
        return self.current_stock <= self.min_stock


class RecipeIngredient(Base):
    """Links menu items to their required inventory ingredients."""
    __tablename__ = "recipe_ingredients"

    id = Column(Integer, primary_key=True, index=True)
    menu_item_id = Column(Integer, ForeignKey("menu_items.id"), nullable=False)
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id"), nullable=False)
    quantity_needed = Column(Float, nullable=False)

    menu_item = relationship("MenuItem", back_populates="recipe_ingredients")
    inventory_item = relationship("InventoryItem", back_populates="recipe_ingredients")


class StockLogType(str, enum.Enum):
    IN = "in"
    OUT = "out"
    ADJUST = "adjust"
    WASTE = "waste"


class StockLog(Base):
    __tablename__ = "stock_logs"

    id = Column(Integer, primary_key=True, index=True)
    inventory_item_id = Column(Integer, ForeignKey("inventory_items.id"), nullable=False)
    log_type = Column(SAEnum(StockLogType), nullable=False)
    quantity = Column(Float, nullable=False)
    note = Column(Text, default="")
    logged_at = Column(DateTime, default=datetime.utcnow)

    inventory_item = relationship("InventoryItem", back_populates="stock_logs")


class Staff(Base):
    __tablename__ = "staff"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    role = Column(String(50), default="ホール")
    hourly_wage = Column(Float, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    shifts = relationship("Shift", back_populates="staff")


class Shift(Base):
    __tablename__ = "shifts"

    id = Column(Integer, primary_key=True, index=True)
    staff_id = Column(Integer, ForeignKey("staff.id"), nullable=False)
    shift_date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    break_minutes = Column(Integer, default=0)
    memo = Column(Text, default="")

    staff = relationship("Staff", back_populates="shifts")

    @property
    def work_hours(self) -> float:
        start_dt = datetime.combine(self.shift_date, self.start_time)
        end_dt = datetime.combine(self.shift_date, self.end_time)
        total_minutes = (end_dt - start_dt).total_seconds() / 60 - self.break_minutes
        return round(max(0, total_minutes) / 60, 2)
