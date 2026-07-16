from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import Product, StockMovement, MovementType
from app.schemas.schemas import (
    StockSummary,
    StockAlert,
    StockMovementInput,
    StockMovementOut,
    StockMovementFrontendOut,
    StockAdjustFrontend,
)

router = APIRouter(prefix="/api/v1/stock", tags=["stock"])


def _apply_movement(product: Product, movement_type: str, quantity: int) -> int:
    """Apply stock movement. Returns new stock level. Raises ValueError on invalid."""
    if movement_type == "stock_in":
        return product.current_stock + quantity
    elif movement_type == "stock_out":
        if product.current_stock < quantity:
            raise ValueError(f"สต็อกไม่พอ: มี {product.current_stock} ต้องการ {quantity}")
        return product.current_stock - quantity
    elif movement_type == "adjustment":
        return quantity
    elif movement_type == "return":
        return product.current_stock + quantity
    elif movement_type == "damaged":
        if product.current_stock < quantity:
            raise ValueError(f"สต็อกไม่พอ: มี {product.current_stock} ต้องการ {quantity}")
        return product.current_stock - quantity
    else:
        raise ValueError(f"Unknown movement type: {movement_type}")


@router.get("/summary", response_model=StockSummary)
async def stock_summary(db: AsyncSession = Depends(get_db)):
    total_result = await db.execute(
        select(func.count(Product.id)).where(Product.is_active == True)
    )
    total_products = total_result.scalar() or 0

    result = await db.execute(
        select(Product).where(Product.is_active == True)
    )
    products = result.scalars().all()

    total_stock_value = sum(p.cost_price * p.current_stock for p in products)
    total_items = sum(p.current_stock for p in products)
    low_stock_count = sum(1 for p in products if 0 < p.current_stock <= p.min_stock)
    out_of_stock_count = sum(1 for p in products if p.current_stock == 0)

    return StockSummary(
        total_products=total_products,
        total_stock_value=round(total_stock_value, 2),
        low_stock_count=low_stock_count,
        out_of_stock_count=out_of_stock_count,
        total_items=total_items,
    )


@router.get("/alerts", response_model=list[StockAlert])
async def stock_alerts(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Product)
        .where(Product.is_active == True)
        .where(Product.current_stock <= Product.min_stock)
        .order_by(Product.current_stock)
    )
    products = result.scalars().all()

    alerts = []
    for p in products:
        status = "critical" if p.current_stock <= 5 else "warning"
        alerts.append(
            StockAlert(
                id=p.id,
                sku=p.sku,
                name=p.name,
                current_stock=p.current_stock,
                min_stock=p.min_stock,
                status=status,
            )
        )
    return alerts


@router.get("/{product_id}/movements", response_model=list[StockMovementOut])
async def list_movements(product_id: int, db: AsyncSession = Depends(get_db)):
    # Verify product exists
    result = await db.execute(select(Product).where(Product.id == product_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Product not found")

    result = await db.execute(
        select(StockMovement)
        .where(StockMovement.product_id == product_id)
        .order_by(StockMovement.created_at.desc())
        .limit(100)
    )
    movements = result.scalars().all()
    return [StockMovementOut.model_validate(m) for m in movements]


@router.post("/{product_id}/movements", response_model=StockMovementOut, status_code=201)
async def create_movement(
    product_id: int,
    data: StockMovementInput,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    stock_before = product.current_stock

    try:
        new_stock = _apply_movement(product, data.movement_type, data.quantity)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    product.current_stock = new_stock
    product.updated_at = datetime.now(timezone.utc)

    movement = StockMovement(
        product_id=product_id,
        movement_type=MovementType(data.movement_type),
        quantity=data.quantity,
        stock_before=stock_before,
        stock_after=new_stock,
        note=data.note,
        created_at=datetime.now(timezone.utc),
    )
    db.add(movement)
    await db.flush()
    await db.refresh(movement)

    return StockMovementOut.model_validate(movement)


# ── Frontend-Compatible Endpoints ──────────────────────
# Match the frontend client.ts API surface:
#   POST /stock/add/{id}, /stock/remove/{id}, /stock/adjust/{id}
#   GET  /stock/transactions, /stock/transactions/{id}
# Response uses frontend field names: type, quantity_before, quantity_after


async def _create_frontend_movement(
    product_id: int,
    movement_type: str,
    data: StockAdjustFrontend,
    db: AsyncSession,
) -> StockMovementFrontendOut:
    """Shared logic for frontend-compatible stock endpoints."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    stock_before = product.current_stock
    try:
        new_stock = _apply_movement(product, movement_type, data.quantity)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    product.current_stock = new_stock
    product.updated_at = datetime.now(timezone.utc)

    movement = StockMovement(
        product_id=product_id,
        movement_type=MovementType(movement_type),
        quantity=data.quantity,
        stock_before=stock_before,
        stock_after=new_stock,
        note=data.note,
        created_at=datetime.now(timezone.utc),
    )
    db.add(movement)
    await db.flush()
    await db.refresh(movement)
    return StockMovementFrontendOut.from_movement(movement)


@router.post("/add/{product_id}", response_model=StockMovementFrontendOut, status_code=201)
async def stock_add_frontend(
    product_id: int,
    data: StockAdjustFrontend,
    db: AsyncSession = Depends(get_db),
):
    """Frontend-compatible: stock_in via POST /stock/add/{id}."""
    return await _create_frontend_movement(product_id, "stock_in", data, db)


@router.post("/remove/{product_id}", response_model=StockMovementFrontendOut, status_code=201)
async def stock_remove_frontend(
    product_id: int,
    data: StockAdjustFrontend,
    db: AsyncSession = Depends(get_db),
):
    """Frontend-compatible: stock_out via POST /stock/remove/{id}."""
    return await _create_frontend_movement(product_id, "stock_out", data, db)


@router.post("/adjust/{product_id}", response_model=StockMovementFrontendOut, status_code=201)
async def stock_adjust_frontend(
    product_id: int,
    data: StockAdjustFrontend,
    db: AsyncSession = Depends(get_db),
):
    """Frontend-compatible: adjustment via POST /stock/adjust/{id}."""
    return await _create_frontend_movement(product_id, "adjustment", data, db)


@router.get("/transactions", response_model=list[StockMovementFrontendOut])
async def list_all_transactions_frontend(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Frontend-compatible: list all stock transactions with frontend field names."""
    offset = (page - 1) * page_size
    result = await db.execute(
        select(StockMovement)
        .order_by(StockMovement.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    movements = result.scalars().all()
    return [StockMovementFrontendOut.from_movement(m) for m in movements]


@router.get("/transactions/{product_id}", response_model=list[StockMovementFrontendOut])
async def list_product_transactions_frontend(
    product_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Frontend-compatible: list product transactions with frontend field names."""
    # Verify product exists
    result = await db.execute(select(Product).where(Product.id == product_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Product not found")

    offset = (page - 1) * page_size
    result = await db.execute(
        select(StockMovement)
        .where(StockMovement.product_id == product_id)
        .order_by(StockMovement.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    movements = result.scalars().all()
    return [StockMovementFrontendOut.from_movement(m) for m in movements]
