from datetime import datetime
from pydantic import BaseModel, Field


# ── Product Schemas (match frontend types/index.ts) ────

class ProductInput(BaseModel):
    """Matches frontend ProductInput. current_stock accepted for tests but defaults to 0."""
    sku: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    description: str | None = None
    category: str = Field(..., max_length=100)
    unit: str = Field(default="ชิ้น", max_length=50)
    unit_price: float = Field(..., gt=0)
    cost_price: float = Field(default=0, ge=0)
    min_stock: int = Field(default=10, ge=0)
    max_stock: int = Field(default=99999, ge=0)
    current_stock: int = Field(default=0, ge=0)  # for test convenience, frontend omits this


class ProductUpdate(BaseModel):
    """Partial update — all fields optional."""
    sku: str | None = Field(None, max_length=50)
    name: str | None = Field(None, max_length=255)
    description: str | None = None
    category: str | None = Field(None, max_length=100)
    unit: str | None = Field(None, max_length=50)
    unit_price: float | None = Field(None, gt=0)
    cost_price: float | None = Field(None, ge=0)
    min_stock: int | None = Field(None, ge=0)
    max_stock: int | None = Field(None, ge=0)


class ProductOut(BaseModel):
    """Matches frontend Product interface exactly."""
    id: int
    sku: str
    name: str
    description: str | None
    category: str
    unit: str
    unit_price: float
    cost_price: float
    current_stock: int
    min_stock: int
    max_stock: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductListResponse(BaseModel):
    """Matches frontend ProductListResponse exactly."""
    total: int
    page: int
    page_size: int
    items: list[ProductOut]


# ── Stock Schemas (match frontend types/index.ts) ──────

class StockSummary(BaseModel):
    total_products: int
    total_stock_value: float
    low_stock_count: int
    out_of_stock_count: int
    total_items: int


class StockAlert(BaseModel):
    id: int
    sku: str
    name: str
    current_stock: int
    min_stock: int
    status: str  # "critical" or "warning"


class StockMovementInput(BaseModel):
    """Matches frontend StockMovementInput exactly."""
    movement_type: str = Field(..., pattern="^(stock_in|stock_out|adjustment|return|damaged)$")
    quantity: int = Field(..., gt=0)
    note: str | None = None


class StockMovementOut(BaseModel):
    """Matches frontend StockMovement interface. Extra fields for audit."""
    id: int
    product_id: int
    movement_type: str
    quantity: int
    stock_before: int
    stock_after: int
    note: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Frontend-Compatible Schemas (adapt to frontend field names) ──

class ProductFrontendOut(BaseModel):
    """Matches frontend Product interface exactly: quantity/min_quantity/selling_price."""
    id: int
    name: str
    sku: str
    category: str
    description: str | None = None
    unit: str
    quantity: int          # maps from current_stock
    min_quantity: int      # maps from min_stock
    cost_price: float
    selling_price: float   # maps from unit_price
    low_stock: bool        # computed
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_product(cls, p) -> "ProductFrontendOut":
        return cls(
            id=p.id,
            name=p.name,
            sku=p.sku,
            category=p.category,
            description=p.description,
            unit=p.unit,
            quantity=p.current_stock,
            min_quantity=p.min_stock,
            cost_price=p.cost_price,
            selling_price=p.unit_price,
            low_stock=0 < p.current_stock <= p.min_stock,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )


class ProductFrontendListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[ProductFrontendOut]


class StockMovementFrontendOut(BaseModel):
    """Matches frontend StockTransaction interface: type/quantity_before/quantity_after."""
    id: int
    product_id: int
    type: str              # maps from movement_type
    quantity: int
    quantity_before: int   # maps from stock_before
    quantity_after: int    # maps from stock_after
    note: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_movement(cls, m) -> "StockMovementFrontendOut":
        return cls(
            id=m.id,
            product_id=m.product_id,
            type=m.movement_type.value if hasattr(m.movement_type, 'value') else str(m.movement_type),
            quantity=m.quantity,
            quantity_before=m.stock_before,
            quantity_after=m.stock_after,
            note=m.note,
            created_at=m.created_at,
        )


class StockAdjustFrontend(BaseModel):
    """Matches frontend StockAdjust: {quantity, note}."""
    quantity: int = Field(..., gt=0)
    note: str | None = None
