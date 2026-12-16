"""
관제형 대시보드 집계 테스트 (메모리 SQLite)
실행: cd backend && python -m pytest tests/test_dashboard_overview.py -q
"""

import asyncio
from datetime import date, datetime, timedelta

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import models
from app.api.v1.endpoints.dashboard import get_dashboard_overview, get_system_health
from app.db.base import Base

TABLES = ["users", "customers", "projects", "server_inventories", "warranties", "part_inventories",
          "part_usages", "audit_logs", "warranty_worker_statuses"]


def run(fn):
    async def main():
        engine = create_async_engine("sqlite+aiosqlite://")
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: Base.metadata.create_all(
                c, tables=[Base.metadata.tables[t] for t in TABLES if t in Base.metadata.tables]))
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            today = date.today()
            db.add_all([
                models.User(id=1, email="a@x", password_hash="x", name="박재일"),
                models.Customer(id=1, code="C1", name="쿠팡FC"),
                models.Project(id=1, po_number="P1", name="증설", customer_id=1, status="IN_PROGRESS",
                               scheduled_date=date(today.year, 3, 10),
                               completion_checklist={"FIELD_INSTALL": True}),
                models.Project(id=2, po_number="P2", name="완료건", customer_id=1, status="COMPLETED",
                               scheduled_date=date(today.year, 3, 2), completed_at=datetime(today.year, 4, 1)),
                models.ServerInventory(id=1, serial_tag="S1", model="R760", project_id=1, status="DELIVERED"),
                models.ServerInventory(id=2, serial_tag="S2", model="R760", project_id=2, status="DELIVERED"),
                models.ServerInventory(id=3, serial_tag="S3", model="R650", status="IN_STOCK"),
                models.Warranty(server_id=1, start_date=today - timedelta(days=1000), end_date=today + timedelta(days=20)),
                models.Warranty(server_id=2, start_date=today, end_date=today + timedelta(days=400)),
                models.PartInventory(id=1, category="DISK", model="SSD", qty=10),
                models.PartUsage(part_id=1, used_date=date(today.year, 5, 3), customer_id=1, qty=3),
                models.AuditLog(user_id=1, action="CREATE", resource_type="PART", resource_id=1, after={"model": "SSD"}),
            ])
            await db.commit()
            result = await fn(db)
        await engine.dispose()
        return result
    return asyncio.run(main())


def test_overview():
    data = run(lambda db: get_dashboard_overview(year=None, db=db, current_user=None)).data
    m = {r["month"]: r for r in data["monthly"]}
    assert m[3]["servers"] == 2 and m[5]["parts_out"] == 3 and m[4]["projects_completed"] == 1
    assert data["server_status"] == {"DELIVERED": 2, "IN_STOCK": 1}
    assert data["parts_total"] == 10 and data["completed_year"] == 1
    assert data["warranty"]["d30"] == 1 and data["warranty"]["items"][0]["serial_tag"] == "S1"
    assert data["warranty"]["items"][0]["customer"] == "쿠팡FC"
    assert data["in_progress"][0]["checklist_done"] == 1
    assert data["events"][0]["summary"] == "SSD" and data["events"][0]["user"] == "박재일"


def test_health():
    data = run(lambda db: get_system_health(db=db, current_user=None)).data
    states = {i["key"]: i["state"] for i in data["items"]}
    assert states["DB"] == "OK" and states["HPE"] == "OFF"
