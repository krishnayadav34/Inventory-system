from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import Product
from app.schemas.schemas import ProductInput, ProductUpdate, ProductOut, ProductListResponse
from app.schemas.schemas import ProductFrontendOut, ProductFrontendListResponse

router = APIRouter(prefix="/api/v1/products", tags=["products"])


@router.get("/categories", response_model=list[str])
async def list_categories(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Product.category)
        .where(Product.is_active == True)
        .distinct()
        .order_by(Product.category)
    )
    return [row[0] for row in result.all()]


@router.get("", response_model=ProductListResponse)
async def list_products(
    search: str | None = Query(None, description="Search in name, sku, description"),
    category: str | None = Query(None),
    is_active: bool | None = Query(None),
    low_stock: bool | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Product)
    count_stmt = select(func.count(Product.id))

    filters = []
    if is_active is not None:
        filters.append(Product.is_active == is_active)
    else:
        filters.append(Product.is_active == True)

    if category:
        filters.append(Product.category == category)

    if search:
        pattern = f"%{search}%"
        filters.append(
            or_(
                Product.name.ilike(pattern),
                Product.sku.ilike(pattern),
                Product.description.ilike(pattern),
            )
        )

    if low_stock:
        filters.append(Product.current_stock <= Product.min_stock)

    for f in filters:
        stmt = stmt.where(f)
        count_stmt = count_stmt.where(f)

    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    stmt = stmt.order_by(Product.name).offset(offset).limit(page_size)
    result = await db.execute(stmt)
    products = result.scalars().all()

    return ProductListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[ProductOut.model_validate(p) for p in products],
    )


# ── Frontend-Compatible Endpoints (must be before /{product_id}) ──
# Match frontend client.ts: /products/low-stock, /products/search, /products/frontend
# Field mapping: current_stock→quantity, min_stock→min_quantity, unit_price→selling_price


@router.get("/low-stock", response_model=ProductFrontendListResponse)
async def list_low_stock_frontend(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Frontend-compatible: returns products with low_stock flag using frontend field names."""
    count_stmt = select(func.count(Product.id)).where(
        Product.is_active == True,
        Product.current_stock <= Product.min_stock,
    )
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    stmt = (
        select(Product)
        .where(Product.is_active == True, Product.current_stock <= Product.min_stock)
        .order_by(Product.current_stock, Product.name)
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    products = result.scalars().all()

    return ProductFrontendListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[ProductFrontendOut.from_product(p) for p in products],
    )


@router.get("/search", response_model=ProductFrontendListResponse)
async def search_products_frontend(
    q: str = Query(..., description="Search query"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Frontend-compatible: search products by name/sku with frontend field names."""
    pattern = f"%{q}%"
    filters = [
        Product.is_active == True,
        or_(
            Product.name.ilike(pattern),
            Product.sku.ilike(pattern),
            Product.description.ilike(pattern),
        ),
    ]

    count_stmt = select(func.count(Product.id)).where(*filters)
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    stmt = (
        select(Product)
        .where(*filters)
        .order_by(Product.name)
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    products = result.scalars().all()

    return ProductFrontendListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[ProductFrontendOut.from_product(p) for p in products],
    )


@router.get("/frontend", response_model=ProductFrontendListResponse)
async def list_products_frontend(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Frontend-compatible: list all active products with frontend field names."""
    count_stmt = select(func.count(Product.id)).where(Product.is_active == True)
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    stmt = (
        select(Product)
        .where(Product.is_active == True)
        .order_by(Product.name)
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(stmt)
    products = result.scalars().all()

    return ProductFrontendListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[ProductFrontendOut.from_product(p) for p in products],
    )


# ── Parameterized routes (/{product_id} must be AFTER static routes) ────────


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return ProductOut.model_validate(product)


@router.post("", response_model=ProductOut, status_code=201)
async def create_product(data: ProductInput, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.sku == data.sku))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"SKU '{data.sku}' already exists")

    now = datetime.now(timezone.utc)
    product = Product(
        sku=data.sku,
        name=data.name,
        description=data.description,
        category=data.category,
        unit=data.unit,
        unit_price=data.unit_price,
        cost_price=data.cost_price,
        min_stock=data.min_stock,
        max_stock=data.max_stock,
        current_stock=data.current_stock,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return ProductOut.model_validate(product)


@router.patch("/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    update_data = data.model_dump(exclude_unset=True)
    if "sku" in update_data and update_data["sku"] != product.sku:
        dup = await db.execute(select(Product).where(Product.sku == update_data["sku"]))
        if dup.scalar_one_or_none():
            raise HTTPException(status_code=409, detail=f"SKU '{update_data['sku']}' already exists")

    for key, value in update_data.items():
        setattr(product, key, value)

    product.updated_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(product)
    return ProductOut.model_validate(product)


@router.delete("/{product_id}", status_code=204)
async def deactivate_product(product_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    product.is_active = False
    product.updated_at = datetime.now(timezone.utc)
    await db.flush()
