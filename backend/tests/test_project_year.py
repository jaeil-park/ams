"""
프로젝트 연도 분류 (납품일정 기준, 없으면 등록일) 테스트
실행: cd backend && python -m pytest tests/test_project_year.py -q
"""

import asyncio
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import models
from app.api.v1.endpoints.projects import _project_year
from app.db.base import Base

TABLES = ["users", "customers", "projects"]


def test_project_year_uses_scheduled_date_then_created_at():
    async def main():
        engine = create_async_engine("sqlite+aiosqlite://")
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: Base.metadata.create_all(
                c, tables=[Base.metadata.tables[t] for t in TABLES]))
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            db.add(models.Customer(id=1, code="C1", name="쿠팡FC"))
            db.add_all([
                models.Project(po_number="P1", name="25년 납품", customer_id=1,
                               scheduled_date=date(2025, 12, 30), created_at=datetime(2026, 1, 5)),
                models.Project(po_number="P2", name="납품일정 없음", customer_id=1,
                               created_at=datetime(2026, 3, 2)),
                models.Project(po_number="P3", name="27년 예정", customer_id=1,
                               scheduled_date=date(2027, 1, 10), created_at=datetime(2026, 12, 1)),
            ])
            await db.commit()
            rows = (await db.execute(
                select(models.Project.po_number, _project_year()).order_by(models.Project.po_number)
            )).all()
            in_2026 = (await db.execute(
                select(models.Project.po_number).where(_project_year() == 2026)
            )).scalars().all()
        await engine.dispose()
        return rows, in_2026

    rows, in_2026 = asyncio.run(main())
    assert [(po, int(y)) for po, y in rows] == [("P1", 2025), ("P2", 2026), ("P3", 2027)]
    assert in_2026 == ["P2"]
