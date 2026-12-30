"""NAS 로그인·계정 삭제 테스트 (메모리 SQLite, 가짜 DSM) — python -m pytest tests/test_nas_login.py -q"""

import asyncio

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import models
from app.api.v1.endpoints import auth, users
from app.core.config import settings
from app.core.deps import get_db
from app.core.security import get_password_hash
from app.db.base import Base
from app.services import nas_auth

TABLES = ["users", "audit_logs", "login_throttles", "customers", "projects", "approvals"]


def run(monkeypatch, body, url="http://nas:5000"):
    calls = []

    def dsm(request):
        form = dict(httpx.QueryParams(request.content.decode()))
        calls.append((request.method, str(request.url), form))
        if form["method"] == "logout":
            return httpx.Response(200, json={"success": True})
        code = {"wrong": 400, "expired": 409, "blocked": 407, "weird": 999}.get(form["passwd"])
        # 모르는 앱 이름은 402, DSM 화면 권한이 없는 계정은 FileStation 만 허용
        if not code and form["session"] not in {"fsonly": ("FileStation",), "noperm": ()}.get(
                form["account"], ("webui", "FileStation")):
            code = 402
        if form["account"] == "otp" and not code and form.get("otp_code") != "123456":
            code = 404 if form.get("otp_code") else 403
        if code:
            return httpx.Response(200, json={"success": False, "error": {"code": code}})
        return httpx.Response(200, json={"success": True, "data": {"sid": "s1"}})

    async def main():
        engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: Base.metadata.create_all(c, tables=[Base.metadata.tables[t] for t in TABLES]))
        maker = async_sessionmaker(engine, expire_on_commit=False)
        async with maker() as db:
            db.add_all([
                models.User(id=1, email="root@x", password_hash=get_password_hash("pw"), name="비상", role="ADMIN"),
                models.User(id=2, email="kim@x", password_hash=get_password_hash("pw"), name="김직원"),
                models.User(id=3, email="old@x", password_hash="x", name="퇴사자", is_active=False),
            ])
            await db.commit()

        async def _db():
            async with maker() as s:
                try:
                    yield s
                    await s.commit()
                except Exception:
                    await s.rollback()
                    raise

        app = FastAPI()
        app.include_router(auth.router, prefix="/auth")
        app.include_router(users.router, prefix="/users")
        app.dependency_overrides[get_db] = _db
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
            async def login(u, p, otp=""):
                return await c.post("/auth/login", data={"username": u, "password": p, "otp_code": otp})

            async def head(u, p):
                r = await login(u, p)
                assert r.status_code == 200, r.text
                return {"Authorization": "Bearer " + r.json()["access_token"]}
            await body(c, login, head, maker, calls)
        await engine.dispose()

    monkeypatch.setattr(settings, "NAS_AUTH_URL", url)
    real = nas_auth.verify_nas_login

    async def fake(a, p, o=""):
        await real(a, p, o, transport=httpx.MockTransport(dsm))
    monkeypatch.setattr(auth, "verify_nas_login", fake)
    asyncio.run(main())


def test_first_login_waits_for_admin_then_works(monkeypatch):
    async def body(c, login, head, maker, calls):
        r = await login("Hong", "good")
        assert r.status_code == 403 and r.headers["x-auth-reason"] == "PENDING"
        assert calls[0][0] == "POST" and "good" not in calls[0][1]
        assert calls[-1][2]["method"] == "logout"
        root = await head("root@x", "pw")
        nas = [u for u in (await c.get("/users", headers=root)).json()["data"] if u["auth_source"] == "NAS"][0]
        assert nas["email"] == "hong" and nas["is_active"] is False
        assert (await c.patch(f"/users/{nas['id']}", headers=root, json={"password": "x"})).status_code == 400
        assert (await c.patch(f"/users/{nas['id']}", headers=root, json={"is_active": True})).status_code == 200
        me = await c.get("/auth/me", headers=await head("hong", "good"))
        assert me.json()["data"]["email"] == "hong"
        # NAS 계정의 AMS 쪽 임의 비밀번호로는 들어갈 수 없다
        assert (await login("hong", "wrong")).status_code == 401
    run(monkeypatch, body)


@pytest.mark.parametrize("pw,status", [("wrong", 401), ("expired", 403), ("blocked", 503), ("weird", 503)])
def test_dsm_errors(monkeypatch, pw, status):
    async def body(c, login, head, maker, calls):
        assert (await login("hong", pw)).status_code == status
        async with maker() as db:
            assert not (await db.execute(select(models.User).where(models.User.auth_source == "NAS"))).first()
    run(monkeypatch, body)


def test_app_permission(monkeypatch):
    async def body(c, login, head, maker, calls):
        assert (await login("hong", "good")).headers["x-auth-reason"] == "PENDING"
        assert [f["session"] for _, _, f in calls] == ["webui", "webui"]
        assert (await login("fsonly", "good")).headers["x-auth-reason"] == "PENDING"
        assert calls[-1][2]["method"] == "logout" and calls[-1][2]["session"] == "FileStation"
        r = await login("noperm", "good")
        assert r.status_code == 403 and r.headers["x-auth-reason"] == "NAS_DENIED"
        n = len(calls)
        await login("hong", "wrong")
        assert len(calls) == n + 1   # 틀린 비밀번호는 NAS 에 한 번만 보낸다
    run(monkeypatch, body)


def test_otp(monkeypatch):
    async def body(c, login, head, maker, calls):
        r = await login("otp", "good")
        assert r.status_code == 400 and r.headers["x-auth-reason"] == "OTP_REQUIRED"
        assert (await login("otp", "good", "000000")).status_code == 400
        assert (await login("otp", "good", "123456")).headers["x-auth-reason"] == "PENDING"
    run(monkeypatch, body)


def test_lock_after_five_failures_without_asking_nas(monkeypatch):
    async def body(c, login, head, maker, calls):
        for _ in range(5):
            assert (await login("hong", "wrong")).status_code == 401
        n = len(calls)
        assert (await login("HONG", "good")).status_code == 429
        assert len(calls) == n
        for _ in range(5):
            assert (await login("kim@x", "bad")).status_code == 401
        assert (await login("kim@x", "pw")).status_code == 429
        assert (await login("root@x", "pw")).status_code == 200
    run(monkeypatch, body)


def test_disabled_feature_never_calls_nas(monkeypatch):
    async def body(c, login, head, maker, calls):
        assert (await c.get("/auth/config")).json()["data"] == {"nas_login": False}
        assert (await login("hong", "good")).status_code == 401
        assert (await login("kim@x", "pw")).status_code == 200
        assert calls == []
    run(monkeypatch, body, url="")


def test_cleanup_keeps_history_and_emergency_admin(monkeypatch):
    async def body(c, login, head, maker, calls):
        async with maker() as db:
            db.add_all([
                models.User(id=9, email="boss", password_hash="x", name="관리자", role="ADMIN", auth_source="NAS"),
                models.Customer(id=1, code="C1", name="고객"),
                models.Project(id=1, po_number="PO1", name="프로젝트", customer_id=1, completed_by=2),
                models.Approval(id=1, requester_id=2, resource_type="PART_QTY", resource_id=1, status="PENDING", payload={}),
                models.AuditLog(id=1, user_id=2, action="CREATE", resource_type="PROJECT", resource_id=1),
            ])
            await db.commit()
        kim, root, boss = await head("kim@x", "pw"), await head("root@x", "pw"), await head("boss", "good")
        # 수동 계정 관리자는 실행 불가, 비상 계정까지 지우는 요청도 거절
        assert (await c.post("/users/cleanup", headers=root, json={"user_ids": [2, 3]})).status_code == 400
        assert (await c.post("/users/cleanup", headers=boss, json={"user_ids": [1, 2, 3]})).status_code == 400
        assert (await c.delete("/users/1", headers=boss)).status_code == 400
        assert (await c.patch("/users/1", headers=boss, json={"is_active": False})).status_code == 400
        r = await c.post("/users/cleanup", headers=boss, json={"user_ids": [2, 3]})
        assert r.json()["data"] == {"deleted": 2}
        assert {u["id"] for u in (await c.get("/users", headers=boss)).json()["data"]} == {1, 9}
        assert (await login("kim@x", "pw")).status_code == 401
        assert (await c.get("/auth/me", headers=kim)).status_code == 401   # 이미 로그인한 세션도 끊긴다
        assert (await c.patch("/users/2", headers=boss, json={"is_active": True})).status_code == 404
        async with maker() as db:
            assert (await db.get(models.Project, 1)).completed_by == 2
            assert (await db.get(models.Approval, 1)).requester_id == 2
            assert (await db.get(models.AuditLog, 1)).user_id == 2
            assert (await db.get(models.User, 2)).name == "김직원"
    run(monkeypatch, body)
