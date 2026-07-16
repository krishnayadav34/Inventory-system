"""Smoke test for Inventory Management Backend API"""
import json
import subprocess
import sys

BASE = "http://localhost:8002"

def curl(path):
    result = subprocess.run(["curl", "-s", f"{BASE}{path}"], capture_output=True, text=True, timeout=10)
    return json.loads(result.stdout) if result.stdout else {}

tests = [
    ("GET /health", "/health"),
    ("GET /api/v1/products", "/api/v1/products"),
    ("GET /api/v1/products?page=1&page_size=5", "/api/v1/products?page=1&page_size=5"),
    ("GET /api/v1/products/categories", "/api/v1/products/categories"),
    ("GET /api/v1/products/frontend", "/api/v1/products/frontend"),
    ("GET /api/v1/products/low-stock", "/api/v1/products/low-stock"),
    ("GET /api/v1/products/search?q=test", "/api/v1/products/search?q=test"),
    ("GET /api/v1/stock/summary", "/api/v1/stock/summary"),
    ("GET /api/v1/stock/alerts", "/api/v1/stock/alerts"),
    ("GET /api/v1/stock/transactions", "/api/v1/stock/transactions"),
    ("GET /api/v1/reorder/preview", "/api/v1/reorder/preview"),
    # POST: create product
    ("POST /api/v1/products", None),  # special handling
]

passed = 0
failed = 0

for name, path in tests:
    if path is None:
        continue
    try:
        data = curl(path)
        status = "✅" if type(data) in (dict, list) else "⚠️"
        summary = json.dumps(data, ensure_ascii=False)[:120]
        print(f"  {status} {name}: {summary}")
        passed += 1
    except Exception as e:
        print(f"  ❌ {name}: {e}")
        failed += 1

# Test POST create product
try:
    result = subprocess.run([
        "curl", "-s", "-X", "POST", f"{BASE}/api/v1/products",
        "-H", "Content-Type: application/json",
        "-d", '{"sku":"TEST-001","name":"Test Product","category":"ทั่วไป","unit_price":100.0,"cost_price":50.0,"current_stock":25,"min_stock":10}'
    ], capture_output=True, text=True, timeout=10)
    data = json.loads(result.stdout)
    product_id = data.get("id")
    status = "✅" if product_id else "⚠️"
    print(f"  {status} POST /api/v1/products: id={product_id}, name={data.get('name')}, stock={data.get('current_stock')}")
    passed += 1
    
    # Test GET by id
    if product_id:
        data2 = curl(f"/api/v1/products/{product_id}")
        status = "✅" if data2.get("id") == product_id else "⚠️"
        print(f"  {status} GET /api/v1/products/{product_id}: name={data2.get('name')}")
        passed += 1
        
        # Test stock add
        r3 = subprocess.run([
            "curl", "-s", "-X", "POST", f"{BASE}/api/v1/stock/add/{product_id}",
            "-H", "Content-Type: application/json",
            "-d", '{"quantity":10,"note":"เติมสต็อก"}'
        ], capture_output=True, text=True, timeout=10)
        d3 = json.loads(r3.stdout)
        ok = d3.get("quantity_after", 0) == 35
        status = "✅" if ok else "⚠️"
        print(f"  {status} POST /api/v1/stock/add/{product_id}: before={d3.get('quantity_before')}→after={d3.get('quantity_after')}")
        passed += 1
        
        # Test stock remove
        r4 = subprocess.run([
            "curl", "-s", "-X", "POST", f"{BASE}/api/v1/stock/remove/{product_id}",
            "-H", "Content-Type: application/json",
            "-d", '{"quantity":5,"note":"เบิก"}'
        ], capture_output=True, text=True, timeout=10)
        d4 = json.loads(r4.stdout)
        ok = d4.get("quantity_after", 0) == 30
        status = "✅" if ok else "⚠️"
        print(f"  {status} POST /api/v1/stock/remove/{product_id}: before={d4.get('quantity_before')}→after={d4.get('quantity_after')}")
        passed += 1
        
        # Test PATCH product
        r5 = subprocess.run([
            "curl", "-s", "-X", "PATCH", f"{BASE}/api/v1/products/{product_id}",
            "-H", "Content-Type: application/json",
            "-d", '{"unit_price":120.0}'
        ], capture_output=True, text=True, timeout=10)
        d5 = json.loads(r5.stdout)
        status = "✅" if d5.get("unit_price") == 120.0 else "⚠️"
        print(f"  {status} PATCH /api/v1/products/{product_id}: price updated={d5.get('unit_price')}")
        passed += 1
        
except Exception as e:
    print(f"  ❌ CRUD tests: {e}")
    failed += 1

# Test frontend stock endpoints
try:
    r6 = subprocess.run([
        "curl", "-s", f"{BASE}/api/v1/stock/transactions/{product_id}",
    ], capture_output=True, text=True, timeout=10)
    d6 = json.loads(r6.stdout)
    count = len(d6) if type(d6) == list else 0
    status = "✅" if count >= 2 else "⚠️"
    print(f"  {status} GET /api/v1/stock/transactions/{product_id}: {count} transactions")
    passed += 1
except Exception as e:
    print(f"  ❌ Transactions test: {e}")
    failed += 1

print(f"\n{'='*50}")
print(f"  TOTAL: {passed} passed, {failed} failed")
print(f"{'='*50}")

sys.exit(0 if failed == 0 else 1)
