"""Reorder router — batch restock low-stock products."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.core.database import get_db
from app.models.models import Product, StockMovement, MovementType

router = APIRouter(prefix="/api/v1/reorder", tags=["reorder"])


class ReorderItem(BaseModel):
    id: int
    sku: str
    name: str
    current_stock: int
    min_stock: int
    max_stock: int
    unit_price: float
    cost_price: float
    reorder_quantity: int
    total_cost: float

    model_config = {"from_attributes": True}


class ReorderPreview(BaseModel):
    low_stock_count: int
    items: list[ReorderItem]
    total_units: int
    total_cost: float


class ReorderResult(BaseModel):
    message: str
    items_restocked: int
    total_units_added: int
    total_cost: float
    details: list[ReorderItem]


async def _get_low_stock(db: AsyncSession) -> list[Product]:
    result = await db.execute(
        select(Product)
        .where(Product.is_active == True)
        .where(Product.current_stock <= Product.min_stock)
        .order_by(Product.current_stock)
    )
    return list(result.scalars().all())


@router.get("/preview", response_model=ReorderPreview)
async def reorder_preview(db: AsyncSession = Depends(get_db)):
    """แสดงรายการสินค้าที่ต้องสั่งซื้อเพิ่ม (ยังไม่ทำรายการจริง)"""
    products = await _get_low_stock(db)

    items = []
    total_units = 0
    total_cost = 0.0

    for p in products:
        # Reorder up to max_stock, or at least min_stock * 2
        target = max(p.min_stock * 2, p.max_stock)
        qty = target - p.current_stock
        cost = round(qty * p.cost_price, 2)

        items.append(ReorderItem(
            id=p.id,
            sku=p.sku,
            name=p.name,
            current_stock=p.current_stock,
            min_stock=p.min_stock,
            max_stock=p.max_stock,
            unit_price=p.unit_price,
            cost_price=p.cost_price,
            reorder_quantity=qty,
            total_cost=cost,
        ))
        total_units += qty
        total_cost += cost

    return ReorderPreview(
        low_stock_count=len(products),
        items=items,
        total_units=total_units,
        total_cost=round(total_cost, 2),
    )


@router.post("/execute", response_model=ReorderResult)
async def reorder_execute(
    quantity_multiplier: int = 2,
    db: AsyncSession = Depends(get_db),
):
    """ดำเนินการเติมสต็อกสินค้าที่ต่ำกว่า min_stock ทั้งหมด

    quantity_multiplier: ตัวคูณ min_stock เป้าหมาย (default=2, i.e. min_stock*2)
    """
    products = await _get_low_stock(db)

    if not products:
        raise HTTPException(status_code=200, detail="ไม่มีสินค้าที่ต้องเติมสต็อก")

    details = []
    total_units = 0
    total_cost = 0.0
    now = datetime.now(timezone.utc)

    for p in products:
        target = p.min_stock * quantity_multiplier
        qty = target - p.current_stock
        cost = round(qty * p.cost_price, 2)

        stock_before = p.current_stock
        p.current_stock = target
        p.updated_at = now

        movement = StockMovement(
            product_id=p.id,
            movement_type=MovementType.stock_in,
            quantity=qty,
            stock_before=stock_before,
            stock_after=target,
            note=f"🔄 เติมสต็อกอัตโนมัติ (Reorder) — เป้าหมาย {target} หน่วย",
            created_at=now,
        )
        db.add(movement)

        details.append(ReorderItem(
            id=p.id,
            sku=p.sku,
            name=p.name,
            current_stock=target,
            min_stock=p.min_stock,
            max_stock=p.max_stock,
            unit_price=p.unit_price,
            cost_price=p.cost_price,
            reorder_quantity=qty,
            total_cost=cost,
        ))
        total_units += qty
        total_cost += cost

    await db.flush()

    return ReorderResult(
        message=f"เติมสต็อกสำเร็จ {len(details)} รายการ",
        items_restocked=len(details),
        total_units_added=total_units,
        total_cost=round(total_cost, 2),
        details=details,
    )
