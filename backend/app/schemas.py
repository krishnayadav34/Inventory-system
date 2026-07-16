from datetime import datetime
from pydantic import BaseModel, Field


# ── Product Schemas ────────────────────────────────────────

class ProductInput(BaseModel):
    sku: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    description: str | None = None
    category: str = Field(..., max_length=100)
    unit: str = Field(default="ชิ้น", max_length=50)
    unit_price: float = Field(..., gt=0)
    cost_price: float = Field(default=0, ge=0)
    min_stock: int = Field(default=10, ge=0)
    max_stock: int = Field(default=99999, ge=0)


class ProductUpdate(BaseModel):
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
    total: int
    page: int
    page_size: int
    items: list[ProductOut]


# ── Stock Schemas ──────────────────────────────────────────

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
    movement_type: str = Field(..., pattern="^(stock_in|stock_out|adjustment|return|damaged)$")
    quantity: int = Field(..., gt=0)
    note: str | None = None


class StockMovementOut(BaseModel):
    id: int
    product_id: int
    movement_type: str
    quantity: int
    note: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
