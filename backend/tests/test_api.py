"""
Tests for the Inventory Management API
Uses httpx AsyncClient to test against the FastAPI app directly
"""
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import init_db, engine, Base


@pytest.fixture(autouse=True)
def setup_db():
    """Create tables before each test module. Synchronous wrapper for compatibility."""
    import asyncio
    async def _setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
    asyncio.run(_setup())
    yield
    async def _teardown():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    asyncio.run(_teardown())


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ── Health ───────────────────────────────────────────
@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


# ── Product CRUD ─────────────────────────────────────
@pytest.mark.asyncio
async def test_create_product(client: AsyncClient):
    payload = {
        "sku": "PRD-001",
        "name": "น้ำดื่ม ตราสิงห์ 600ml",
        "category": "เครื่องดื่ม",
        "unit": "ขวด",
        "unit_price": 15.0,
        "cost_price": 10.0,
        "current_stock": 100,
        "min_stock": 10,
    }
    resp = await client.post("/api/v1/products", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["sku"] == "PRD-001"
    assert data["current_stock"] == 100
    assert "id" in data


@pytest.mark.asyncio
async def test_create_duplicate_sku(client: AsyncClient):
    payload = {"sku": "DUP-001", "name": "สินค้า 1", "category": "ทั่วไป", "unit_price": 10, "cost_price": 5, "current_stock": 10}
    await client.post("/api/v1/products", json=payload)
    resp = await client.post("/api/v1/products", json=payload)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_list_products(client: AsyncClient):
    # Create a few
    for i in range(3):
        await client.post("/api/v1/products", json={
            "sku": f"TST-00{i}", "name": f"สินค้า {i}", "category": "ทั่วไป",
            "unit_price": max(1, 10 * i), "cost_price": max(1, 5 * i), "current_stock": i * 10, "min_stock": 5,
        })
    resp = await client.get("/api/v1/products")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 3
    assert len(data["items"]) == 3


@pytest.mark.asyncio
async def test_search_products(client: AsyncClient):
    await client.post("/api/v1/products", json={
        "sku": "SRC-001", "name": "โค้ก 1.5L", "category": "เครื่องดื่ม",
        "unit_price": 25, "cost_price": 20, "current_stock": 50, "min_stock": 10,
    })
    await client.post("/api/v1/products", json={
        "sku": "SRC-002", "name": "เป๊ปซี่ 1.5L", "category": "เครื่องดื่ม",
        "unit_price": 25, "cost_price": 20, "current_stock": 0, "min_stock": 5,
    })

    # Search by name
    resp = await client.get("/api/v1/products?search=โค้ก")
    assert resp.json()["total"] == 1

    # Search by category
    resp = await client.get("/api/v1/products?category=เครื่องดื่ม")
    assert resp.json()["total"] == 2

    # Low stock
    resp = await client.get("/api/v1/products?low_stock=true")
    assert resp.json()["total"] == 1  # เป๊ปซี่ stock 0 <= min_stock 5


@pytest.mark.asyncio
async def test_get_product(client: AsyncClient):
    resp = await client.post("/api/v1/products", json={
        "sku": "GET-001", "name": "สินค้าเดี่ยว", "category": "ทั่วไป",
        "unit_price": 100, "cost_price": 50, "current_stock": 20, "min_stock": 5,
    })
    product_id = resp.json()["id"]
    resp = await client.get(f"/api/v1/products/{product_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "สินค้าเดี่ยว"


@pytest.mark.asyncio
async def test_update_product(client: AsyncClient):
    resp = await client.post("/api/v1/products", json={
        "sku": "UPD-001", "name": "ชื่อเก่า", "category": "ทั่วไป",
        "unit_price": 10, "cost_price": 5, "current_stock": 10, "min_stock": 5,
    })
    product_id = resp.json()["id"]
    resp = await client.patch(f"/api/v1/products/{product_id}", json={"name": "ชื่อใหม่", "unit_price": 20})
    assert resp.status_code == 200
    assert resp.json()["name"] == "ชื่อใหม่"
    assert resp.json()["unit_price"] == 20


@pytest.mark.asyncio
async def test_delete_product(client: AsyncClient):
    resp = await client.post("/api/v1/products", json={
        "sku": "DEL-001", "name": "ลบได้", "category": "ทั่วไป",
        "unit_price": 5, "cost_price": 2, "current_stock": 10, "min_stock": 5,
    })
    product_id = resp.json()["id"]
    resp = await client.delete(f"/api/v1/products/{product_id}")
    assert resp.status_code == 204

    # Should still exist but inactive
    resp = await client.get(f"/api/v1/products/{product_id}")
    assert resp.json()["is_active"] is False


# ── Categories ───────────────────────────────────────
@pytest.mark.asyncio
async def test_list_categories(client: AsyncClient):
    await client.post("/api/v1/products", json={
        "sku": "CAT-001", "name": "น้ำ", "category": "เครื่องดื่ม",
        "unit_price": 7, "cost_price": 5, "current_stock": 50, "min_stock": 10,
    })
    await client.post("/api/v1/products", json={
        "sku": "CAT-002", "name": "ขนมปัง", "category": "เบเกอรี่",
        "unit_price": 25, "cost_price": 15, "current_stock": 20, "min_stock": 5,
    })
    resp = await client.get("/api/v1/products/categories")
    assert resp.status_code == 200
    cats = resp.json()
    assert "เครื่องดื่ม" in cats
    assert "เบเกอรี่" in cats


# ── Stock Movements ──────────────────────────────────
@pytest.mark.asyncio
async def test_stock_in(client: AsyncClient):
    resp = await client.post("/api/v1/products", json={
        "sku": "SIN-001", "name": "สินค้ารับเข้า", "category": "ทั่วไป",
        "unit_price": 50, "cost_price": 30, "current_stock": 10, "min_stock": 5,
    })
    pid = resp.json()["id"]

    # Add stock
    resp = await client.post(f"/api/v1/stock/{pid}/movements", json={
        "movement_type": "stock_in", "quantity": 50, "reference": "PO-001", "note": "รับของจากซัพพลายเออร์",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["stock_before"] == 10
    assert data["stock_after"] == 60
    assert data["movement_type"] == "stock_in"

    # Verify product stock updated
    resp = await client.get(f"/api/v1/products/{pid}")
    assert resp.json()["current_stock"] == 60


@pytest.mark.asyncio
async def test_stock_out(client: AsyncClient):
    resp = await client.post("/api/v1/products", json={
        "sku": "SOU-001", "name": "สินค้าขายออก", "category": "ทั่วไป",
        "unit_price": 100, "cost_price": 60, "current_stock": 30, "min_stock": 5,
    })
    pid = resp.json()["id"]

    resp = await client.post(f"/api/v1/stock/{pid}/movements", json={
        "movement_type": "stock_out", "quantity": 10, "reference": "INV-001",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["stock_before"] == 30
    assert data["stock_after"] == 20


@pytest.mark.asyncio
async def test_stock_out_insufficient(client: AsyncClient):
    resp = await client.post("/api/v1/products", json={
        "sku": "SOU-002", "name": "ของน้อย", "category": "ทั่วไป",
        "unit_price": 10, "cost_price": 5, "current_stock": 3, "min_stock": 0,
    })
    pid = resp.json()["id"]

    resp = await client.post(f"/api/v1/stock/{pid}/movements", json={
        "movement_type": "stock_out", "quantity": 10,
    })
    assert resp.status_code == 400
    assert "สต็อกไม่พอ" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_movement_history(client: AsyncClient):
    resp = await client.post("/api/v1/products", json={
        "sku": "HIS-001", "name": "ประวัติ", "category": "ทั่วไป",
        "unit_price": 20, "cost_price": 10, "current_stock": 50, "min_stock": 5,
    })
    pid = resp.json()["id"]

    await client.post(f"/api/v1/stock/{pid}/movements", json={
        "movement_type": "stock_in", "quantity": 20, "reference": "PO-A",
    })
    await client.post(f"/api/v1/stock/{pid}/movements", json={
        "movement_type": "stock_out", "quantity": 5, "reference": "INV-A",
    })

    resp = await client.get(f"/api/v1/stock/{pid}/movements")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert data[0]["movement_type"] in ("stock_in", "stock_out")


# ── Stock Summary & Alerts ───────────────────────────
@pytest.mark.asyncio
async def test_stock_summary(client: AsyncClient):
    await client.post("/api/v1/products", json={
        "sku": "SUM-001", "name": "สินค้า 1", "category": "ทั่วไป",
        "unit_price": 100, "cost_price": 50, "current_stock": 10, "min_stock": 5,
    })
    await client.post("/api/v1/products", json={
        "sku": "SUM-002", "name": "สินค้า 2", "category": "ทั่วไป",
        "unit_price": 200, "cost_price": 100, "current_stock": 0, "min_stock": 5,
    })
    await client.post("/api/v1/products", json={
        "sku": "SUM-003", "name": "สินค้า 3", "category": "ทั่วไป",
        "unit_price": 50, "cost_price": 30, "current_stock": 3, "min_stock": 10,
    })

    resp = await client.get("/api/v1/stock/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_products"] == 3
    assert data["total_items"] == 13  # 10+0+3
    assert data["low_stock_count"] == 1  # SUM-003: stock=3 <= min=10
    assert data["out_of_stock_count"] == 1  # SUM-002: stock=0
    assert data["total_stock_value"] == 590.0  # 10*50 + 0*100 + 3*30


@pytest.mark.asyncio
async def test_low_stock_alerts(client: AsyncClient):
    await client.post("/api/v1/products", json={
        "sku": "ALT-001", "name": "วิกฤต", "category": "ทั่วไป",
        "unit_price": 10, "cost_price": 5, "current_stock": 2, "min_stock": 10,
    })
    await client.post("/api/v1/products", json={
        "sku": "ALT-002", "name": "ต่ำ", "category": "ทั่วไป",
        "unit_price": 10, "cost_price": 5, "current_stock": 8, "min_stock": 10,
    })
    await client.post("/api/v1/products", json={
        "sku": "ALT-003", "name": "ปกติ", "category": "ทั่วไป",
        "unit_price": 10, "cost_price": 5, "current_stock": 50, "min_stock": 10,
    })

    resp = await client.get("/api/v1/stock/alerts")
    assert resp.status_code == 200
    alerts = resp.json()
    assert len(alerts) == 2
    # First should be critical (stock=2)
    assert alerts[0]["status"] == "critical"
    assert alerts[0]["current_stock"] == 2
    # Second should be low
    assert alerts[1]["status"] == "warning"


# ── 404 Handling ─────────────────────────────────────
@pytest.mark.asyncio
async def test_product_not_found(client: AsyncClient):
    resp = await client.get("/api/v1/products/99999")
    assert resp.status_code == 404

    resp = await client.post("/api/v1/stock/99999/movements", json={
        "movement_type": "stock_in", "quantity": 10,
    })
    assert resp.status_code == 404
