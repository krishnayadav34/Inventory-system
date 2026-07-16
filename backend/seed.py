"""Seed the inventory database with sample Thai retail products."""
import asyncio
from datetime import datetime, timezone
from app.core.database import async_session, init_db
from app.models.models import Product, StockMovement, MovementType

SEED_PRODUCTS = [
    {"sku": "DRK-001", "name": "น้ำดื่ม 600ml", "description": "น้ำดื่มบรรจุขวด PET 600 มล.", "category": "เครื่องดื่ม", "unit": "ขวด", "unit_price": 10, "cost_price": 6, "current_stock": 240, "min_stock": 50, "max_stock": 500},
    {"sku": "DRK-002", "name": "โค้ก 325ml", "description": "โคคา-โคล่า กระป๋อง 325 มล.", "category": "เครื่องดื่ม", "unit": "กระป๋อง", "unit_price": 15, "cost_price": 10, "current_stock": 180, "min_stock": 30, "max_stock": 300},
    {"sku": "DRK-003", "name": "ชาเขียวโออิชิ 380ml", "description": "ชาเขียวพร้อมดื่ม ขวด PET", "category": "เครื่องดื่ม", "unit": "ขวด", "unit_price": 20, "cost_price": 14, "current_stock": 8, "min_stock": 20, "max_stock": 200},
    {"sku": "SNK-001", "name": "เลย์ รสออริจินัล", "description": "มันฝรั่งทอดกรอบ ถุงใหญ่ 70g", "category": "ขนมขบเคี้ยว", "unit": "ซอง", "unit_price": 30, "cost_price": 22, "current_stock": 45, "min_stock": 20, "max_stock": 150},
    {"sku": "SNK-002", "name": "ปาปริก้า รสสาหร่าย", "description": "ขนมอบกรอบแผ่นบาง รสสาหร่าย", "category": "ขนมขบเคี้ยว", "unit": "ซอง", "unit_price": 20, "cost_price": 14, "current_stock": 0, "min_stock": 15, "max_stock": 120},
    {"sku": "INS-001", "name": "มาม่า รสต้มยำกุ้ง", "description": "บะหมี่กึ่งสำเร็จรูป ซองเล็ก 55g", "category": "อาหารสำเร็จรูป", "unit": "ซอง", "unit_price": 7, "cost_price": 5, "current_stock": 360, "min_stock": 100, "max_stock": 600},
    {"sku": "INS-002", "name": "ปลากระป๋อง ปุ้มปุ้ย", "description": "ปลาซาร์ดีนในซอสมะเขือเทศ 155g", "category": "อาหารสำเร็จรูป", "unit": "กระป๋อง", "unit_price": 18, "cost_price": 13, "current_stock": 72, "min_stock": 30, "max_stock": 200},
    {"sku": "HOM-001", "name": "น้ำยาล้างจาน 500ml", "description": "น้ำยาล้างจานสูตรมะนาว ขวดปั๊ม", "category": "ของใช้ในบ้าน", "unit": "ขวด", "unit_price": 45, "cost_price": 32, "current_stock": 95, "min_stock": 20, "max_stock": 150},
    {"sku": "HOM-002", "name": "ผงซักฟอก 1kg", "description": "ผงซักฟอกสูตรเข้มข้น ถุง 1 กก.", "category": "ของใช้ในบ้าน", "unit": "ถุง", "unit_price": 89, "cost_price": 65, "current_stock": 12, "min_stock": 15, "max_stock": 100},
    {"sku": "CLN-001", "name": "เจลล้างหน้า 100g", "description": "เจลล้างหน้าสูตรอ่อนโยน 100 กรัม", "category": "ความงาม", "unit": "หลอด", "unit_price": 129, "cost_price": 85, "current_stock": 35, "min_stock": 10, "max_stock": 80},
    {"sku": "CLN-002", "name": "แชมพู 200ml", "description": "แชมพูสระผมสูตรสมุนไพร", "category": "ความงาม", "unit": "ขวด", "unit_price": 79, "cost_price": 52, "current_stock": 0, "min_stock": 12, "max_stock": 90},
    {"sku": "SNK-003", "name": "ถั่วลันเตาอบกรอบ", "description": "ถั่วลันเตาอบกรอบ รสเค็ม 100g", "category": "ขนมขบเคี้ยว", "unit": "ซอง", "unit_price": 25, "cost_price": 17, "current_stock": 60, "min_stock": 25, "max_stock": 150},
]

SEED_MOVEMENTS = [
    ("DRK-001", MovementType.stock_in, 300, 0, 300, "รับเข้าครั้งแรก"),
    ("DRK-001", MovementType.stock_out, 60, 300, 240, "ขายหน้าร้าน"),
    ("DRK-002", MovementType.stock_in, 200, 0, 200, "รับเข้าครั้งแรก"),
    ("DRK-002", MovementType.stock_out, 20, 200, 180, "ขายหน้าร้าน"),
    ("SNK-001", MovementType.stock_in, 100, 0, 100, "รับเข้าครั้งแรก"),
    ("SNK-001", MovementType.stock_out, 55, 100, 45, "ขายหน้าร้าน"),
    ("INS-001", MovementType.stock_in, 500, 0, 500, "รับเข้าครั้งแรก"),
    ("INS-001", MovementType.stock_out, 140, 500, 360, "ขายส่ง"),
    ("HOM-001", MovementType.stock_in, 120, 0, 120, "รับเข้าครั้งแรก"),
    ("HOM-001", MovementType.stock_out, 25, 120, 95, "ขายหน้าร้าน"),
    ("HOM-002", MovementType.stock_in, 50, 0, 50, "รับเข้าครั้งแรก"),
    ("HOM-002", MovementType.stock_out, 38, 50, 12, "ขายหน้าร้าน"),
    ("CLN-001", MovementType.stock_in, 60, 0, 60, "รับเข้าครั้งแรก"),
    ("CLN-001", MovementType.stock_out, 25, 60, 35, "ขายหน้าร้าน"),
    ("DRK-003", MovementType.stock_in, 30, 0, 30, "รับเข้าครั้งแรก"),
    ("DRK-003", MovementType.stock_out, 22, 30, 8, "ขายหน้าร้าน"),
    ("INS-002", MovementType.stock_in, 100, 0, 100, "รับเข้าครั้งแรก"),
    ("INS-002", MovementType.stock_out, 28, 100, 72, "ขายหน้าร้าน"),
    ("SNK-003", MovementType.stock_in, 80, 0, 80, "รับเข้าครั้งแรก"),
    ("SNK-003", MovementType.stock_out, 20, 80, 60, "ขายหน้าร้าน"),
]


async def seed():
    await init_db()

    async with async_session() as db:
        from sqlalchemy import select, func
        result = await db.execute(select(func.count(Product.id)))
        count = result.scalar()
        if count and count > 0:
            print(f"Database already has {count} products — skipping seed.")
            return

        now = datetime.now(timezone.utc)
        product_map = {}
        for pdata in SEED_PRODUCTS:
            product = Product(
                sku=pdata["sku"],
                name=pdata["name"],
                description=pdata["description"],
                category=pdata["category"],
                unit=pdata["unit"],
                unit_price=pdata["unit_price"],
                cost_price=pdata["cost_price"],
                current_stock=pdata["current_stock"],
                min_stock=pdata["min_stock"],
                max_stock=pdata["max_stock"],
                is_active=True,
                created_at=now,
                updated_at=now,
            )
            db.add(product)
            product_map[pdata["sku"]] = product

        await db.flush()

        for sku, mtype, qty, before, after, note in SEED_MOVEMENTS:
            product = product_map[sku]
            movement = StockMovement(
                product_id=product.id,
                movement_type=mtype,
                quantity=qty,
                stock_before=before,
                stock_after=after,
                note=note,
                created_at=now,
            )
            db.add(movement)

        await db.commit()
        print(f"✅ Seeded {len(SEED_PRODUCTS)} products and {len(SEED_MOVEMENTS)} movements.")


if __name__ == "__main__":
    asyncio.run(seed())
