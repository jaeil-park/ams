"""
목록 열 정렬 (sort/order 파라미터) 테스트
실행: cd backend && python -m pytest tests/test_list_sorting.py -q
"""

import asyncio
from datetime import date, datetime

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import models
from app.api.v1.endpoints import approvals, audit_logs, customers, inventory, parts, projects, system_logs
from app.core.sorting import order_by_clause
from app.db.base import Base


def run(fn):
    async def main():
        engine = create_async_engine("sqlite+aiosqlite://")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            db.add_all([models.Customer(id=1, code="C1", name="쿠팡FC"),
                        models.Customer(id=2, code="C2", name="SK바이오")])
            db.add_all([
                models.Project(po_number="P1", name="나", customer_id=1, scheduled_date=date(2026, 12, 9),
                               created_at=datetime(2026, 1, 1)),
                models.Project(po_number="P2", name="가", customer_id=2, scheduled_date=date(2026, 12, 16),
                               created_at=datetime(2026, 2, 1)),
                models.Project(po_number="P3", name="다", customer_id=1, scheduled_date=None,
                               created_at=datetime(2026, 3, 1)),
            ])
            await db.commit()
            result = await fn(db)
        await engine.dispose()
        return result

    return asyncio.run(main())


def kw(**extra):
    base = dict(page=1, limit=20, search=None, status_filter=None, customer_id=None, year=None,
                db=None, current_user=None)
    base.update(extra)
    return base


def test_unknown_field_falls_back_to_default():
    assert order_by_clause("drop table", "asc", {"a": object()}, default=["D"]) == ["D"]


def test_projects_sort_by_column():
    async def go(db):
        async def pos(**s):
            res = await projects.list_projects(**kw(db=db, **s))
            return [p.po_number for p in res.data]
        return (await pos(sort=None, order="asc"),
                await pos(sort="name", order="asc"),
                await pos(sort="customer", order="desc"),
                await pos(sort="scheduled_date", order="desc"))

    default, by_name, by_customer, by_date = run(go)
    assert default == ["P3", "P2", "P1"]            # 기본: 최근 등록순
    assert by_name == ["P2", "P1", "P3"]            # 가, 나, 다
    assert by_customer[-1] == "P2"                  # 고객사명 내림차순: SK바이오가 마지막
    assert by_date == ["P2", "P1", "P3"]            # 빈 납품일정은 항상 맨 뒤


def test_other_lists_accept_every_sort_field():
    """각 목록이 허용한 모든 정렬 필드로 오류 없이 조회되는지 (SQL 생성 확인)."""
    async def go(db):
        for field in ["code", "name", "biz_no", "manager", "phone", "status", "created_at"]:
            await customers.list_customers(page=1, limit=5, search=None, status_filter=None,
                                           sort=field, order="desc", db=db, current_user=None)
        for field in ["in_date", "serial_tag", "model", "status", "project_id"]:
            await inventory.list_inventory(page=1, limit=5, search=None, status_filter=None, project_id=None,
                                           location=None, sort=field, order="asc", db=db, current_user=None)
        for field in ["used_date", "part", "category", "qty", "customer", "po_number", "location", "reason"]:
            await parts.list_part_usage_history(page=1, limit=5, search=None, date_from=None, date_to=None,
                                                sort=field, order="asc", db=db, current_user=None)
        for field in ["id", "resource_type", "status", "created_at"]:
            await approvals.list_approvals(page=1, limit=5, status_filter=None, sort=field, order="asc",
                                           db=db, current_user=None)
        for field in ["created_at", "action", "resource_type", "resource_id"]:
            await audit_logs.list_audit_logs(page=1, limit=5, user_id=None, resource_type=None, action=None,
                                             date_from=None, date_to=None, sort=field, order="asc",
                                             db=db, current_user=None)
        for field in ["created_at", "level", "status_code", "path", "user_email", "message"]:
            await system_logs.list_system_logs(page=1, limit=5, level=None, date_from=None, date_to=None,
                                               sort=field, order="desc", db=db, current_user=None)
        return True

    assert run(go)
