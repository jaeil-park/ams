"""감사 로그 이름 표시·이전 값 기록 테스트 — python -m pytest tests/test_audit_logs.py -q"""

import asyncio

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models, schemas
from app.api.v1.endpoints.audit_logs import list_audit_logs
from app.api.v1.endpoints.customers import update_customer
from app.db.base import Base


def test_names_and_before_values():
    async def main():
        engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: Base.metadata.create_all(c, tables=[
                Base.metadata.tables[t] for t in ("users", "audit_logs", "customers", "parts_inventory")
                if t in Base.metadata.tables]))
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            admin = models.User(id=1, email="a", password_hash="x", name="관리자", role="ADMIN")
            db.add_all([admin, models.Customer(id=1, code="C1", name="고객", phone="010")])
            db.add_all([
                models.AuditLog(id=101, user_id=1, action="DELETE", resource_type="PROJECT_ATTACHMENT", resource_id=9,
                                before={"filename": "PO.htm"}),
                models.AuditLog(id=102, user_id=None, action="CREATE", resource_type="SERVER_BULK",
                                after={"count": 3, "serials": ["A1", "A2", "A3"]}),
            ])
            await db.commit()
            await update_customer(id=1, obj_in=schemas.CustomerUpdate(phone="011", biz_no=None),
                                  db=db, current_user=admin)
            await db.commit()
            res = await list_audit_logs(page=1, limit=30, user_id=None, resource_type=None, action=None,
                                        date_from=None, date_to=None, sort=None, order="asc", db=db, current_user=admin)
            out = {l.resource_type: schemas.AuditLogOut.model_validate(l) for l in res.data}
            assert out["CUSTOMER"].resource_label == "고객" and out["CUSTOMER"].user_name == "관리자"
            assert out["CUSTOMER"].before["phone"] == "010" and out["CUSTOMER"].after["phone"] == "011"
            assert out["CUSTOMER"].before["biz_no"] is None
            assert out["PROJECT_ATTACHMENT"].resource_label == "PO.htm"
            assert out["SERVER_BULK"].resource_label == "A1 외 2건" and out["SERVER_BULK"].user_name is None
        await engine.dispose()

    asyncio.run(main())
