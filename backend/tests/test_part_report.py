"""
분기 파트 재고 보고 테스트 (메모리 SQLite, 메일은 가짜 발송)
실행: cd backend && python -m pytest tests/test_part_report.py -q
"""

import asyncio
import io
from datetime import date, datetime, timedelta

from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import models
from app.core.config import settings
from app.db.base import Base
from app.services import mailer, part_report
from app.services.part_report import KST, due_period, last_friday, next_scheduled

TABLES = ["users", "customers", "projects", "part_inventories", "report_dispatches"]


def kst(y, m, d, h=10):
    return datetime(y, m, d, h, tzinfo=KST)


# ─── 일정 ─────────────────────────────────────────────────────────────────────

def test_last_friday():
    assert last_friday(2026, 3) == date(2026, 3, 27)
    assert last_friday(2026, 6) == date(2026, 6, 26)
    assert last_friday(2026, 9) == date(2026, 9, 25)
    assert last_friday(2026, 12) == date(2026, 12, 25)
    assert last_friday(2027, 4 - 1) == date(2027, 3, 26)
    assert all(last_friday(2026, m).weekday() == 4 for m in range(1, 13))


def test_due_period():
    assert due_period(kst(2026, 12, 25, 10)) == "2026Q4"
    assert due_period(kst(2026, 12, 25, 8)) is None            # 발송 시각 전
    assert due_period(kst(2026, 12, 24, 23)) is None           # 전날
    assert due_period(kst(2026, 12, 28, 3)) == "2026Q4"        # 서버가 꺼져 있었으면 늦게라도
    assert due_period(kst(2026, 12, 31, 12)) == "2026Q4"
    assert due_period(kst(2027, 1, 1, 0)) is None              # 6일 지나면 건너뜀 (12/25 + 7일)
    assert due_period(kst(2026, 11, 27, 10)) is None           # 분기 말월이 아님
    assert due_period(kst(2027, 3, 26, 9)) == "2027Q1"


def test_next_scheduled():
    assert next_scheduled(kst(2026, 12, 16)) == kst(2026, 12, 25, settings.PART_REPORT_HOUR)
    assert next_scheduled(kst(2026, 12, 25, 10)) == kst(2027, 3, 26, settings.PART_REPORT_HOUR)


# ─── 집계·엑셀 ─────────────────────────────────────────────────────────────────

def _parts():
    P = models.PartInventory
    return [
        (P(category="DISK", model="1.92TB SSD", part_number="MZ7L3", qty=5, status="IN_STOCK", location="A-3"), None),
        (P(category="DISK", model="1.92TB SSD", part_number="MZ7L3", qty=2, status="RMA"), "쿠팡 증설"),
        (P(category="DISK", model="1.92TB SSD", part_number="MZ7L3", qty=1, status="IN_STOCK"), None),
        (P(category="NIC", model="Broadcom 57414", part_number=None, qty=0, status="IN_STOCK",
           purchase_date=date(2026, 1, 2)), None),
    ]


def test_summarize_groups_all_statuses():
    cols, rows = part_report.summarize([p for p, _ in _parts()])
    assert cols == ["IN_STOCK", "RMA"]
    ssd = next(r for r in rows if r["model"] == "1.92TB SSD")
    assert ssd["by_status"] == {"IN_STOCK": 6, "RMA": 2} and ssd["total"] == 8
    nic = next(r for r in rows if r["model"] == "Broadcom 57414")
    assert nic["total"] == 0  # 수량 0 품목도 '모두' 범위라 남긴다


def test_build_xlsx():
    content = part_report.build_xlsx(_parts(), kst(2026, 12, 25))
    wb = load_workbook(io.BytesIO(content))
    assert wb.sheetnames == ["품목별 수량", "상세 목록"]
    ws = wb["품목별 수량"]
    values = [[c.value for c in row] for row in ws.iter_rows(min_row=3)]
    assert values[0] == ["구분", "부품 모델명", "파트넘버", "재고", "RMA", "합계"]
    assert ["DISK", "1.92TB SSD", "MZ7L3", 6, 2, 8] in values
    assert values[-1][0] == "합계" and values[-1][-1] == 8
    detail = [[c.value for c in row] for row in wb["상세 목록"].iter_rows(min_row=4)]
    assert len(detail) == 4
    assert detail[1][6] == "쿠팡 증설"


def test_mail_message_has_xlsx_attachment(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_FROM", "ams@ezenuri.com")
    msg = mailer.build_message(to=["support@ezenuri.com"], subject="s", body="b",
                               attachments=[mailer.Attachment("AMS_파트재고_2026Q4.xlsx", b"x")])
    att = next(msg.iter_attachments())
    assert att.get_filename() == "AMS_파트재고_2026Q4.xlsx"
    assert att.get_content_type() == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert mailer.parse_recipients("a@x.com; b@x.com,") == ["a@x.com", "b@x.com"]


# ─── 정기 발송 (중복 방지·재시도) ──────────────────────────────────────────────

def run(coro_fn, monkeypatch, fail=False):
    sent = []

    async def fake_send(**kw):
        if fail:
            raise RuntimeError("SMTP 연결 실패")
        sent.append(kw)

    monkeypatch.setattr(settings, "SMTP_HOST", "mail.example.com")
    monkeypatch.setattr(settings, "SMTP_FROM", "ams@ezenuri.com")
    monkeypatch.setattr(settings, "PART_REPORT_ENABLED", True)
    monkeypatch.setattr(mailer, "send_mail", fake_send)

    async def main():
        engine = create_async_engine("sqlite+aiosqlite://")
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: Base.metadata.create_all(
                c, tables=[Base.metadata.tables[t] for t in TABLES]))
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as db:
            db.add(models.PartInventory(category="DISK", model="SSD", qty=3))
            await db.commit()
        result = await coro_fn(factory)
        await engine.dispose()
        return result

    return asyncio.run(main()), sent


def test_scheduled_sends_once(monkeypatch):
    async def go(factory):
        now = kst(2026, 12, 25, 9, )
        r1 = await part_report.run_scheduled(now, factory)
        r2 = await part_report.run_scheduled(now + timedelta(hours=1), factory)
        r3 = await part_report.run_scheduled(kst(2026, 12, 26), factory)
        async with factory() as db:
            rows = (await db.execute(select(models.ReportDispatch))).scalars().all()
        return r1, r2, r3, rows

    (r1, r2, r3, rows), sent = run(go, monkeypatch)
    assert (r1, r2, r3) == ("SENT", None, None)
    assert len(sent) == 1 and sent[0]["to"] == ["support@ezenuri.com"]
    assert "2026년 4분기" in sent[0]["subject"]
    assert len(rows) == 1 and rows[0].status == "SENT" and rows[0].period_key == "2026Q4"


def test_scheduled_retries_after_failure(monkeypatch):
    async def go(factory):
        now = kst(2026, 12, 25, 9)
        r1 = await part_report.run_scheduled(now, factory)
        r2 = await part_report.run_scheduled(now + timedelta(minutes=10), factory)   # 재시도 간격 전
        r3 = await part_report.run_scheduled(now + timedelta(minutes=40), factory)
        async with factory() as db:
            row = (await db.execute(select(models.ReportDispatch))).scalar_one()
        return r1, r2, r3, row

    (r1, r2, r3, row), _ = run(go, monkeypatch, fail=True)
    assert (r1, r2, r3) == ("FAILED", None, "FAILED")
    assert row.attempts == 2 and "SMTP" in row.error


def test_not_sent_without_smtp(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_HOST", "")
    assert asyncio.run(part_report.run_scheduled(kst(2026, 12, 25))) is None


def test_send_now_failure_keeps_real_error(monkeypatch):
    """수동 발송이 실패하면 SMTP 오류 그대로 올리고 FAILED 로 기록한다 (rollback 뒤 속성 접근 회귀 방지)."""
    async def go(factory):
        async with factory() as db:
            try:
                await part_report.send_now(db)
            except RuntimeError as e:
                err = str(e)
        async with factory() as db:
            row = (await db.execute(select(models.ReportDispatch))).scalar_one()
        return err, row

    (err, row), _ = run(go, monkeypatch, fail=True)
    assert "SMTP 연결 실패" in err
    assert row.status == "FAILED" and "SMTP" in row.error


def test_send_now_success(monkeypatch):
    async def go(factory):
        async with factory() as db:
            d = await part_report.send_now(db)
            return d.status, d.item_count

    (status, count), sent = run(go, monkeypatch)
    assert status == "SENT" and count == 1 and len(sent) == 1


def test_stale_manual_sending_expires(monkeypatch):
    """SENDING 에 멈춘 수동 발송 기록은 10분 뒤 FAILED 로 정리되고, 최근 것은 그대로 둔다."""
    async def go(factory):
        now = kst(2026, 12, 16, 23)
        async with factory() as db:
            db.add_all([
                models.ReportDispatch(kind=part_report.KIND, period_key="MANUAL-old", status="SENDING",
                                      recipients="x", attempts=1, updated_at=now - timedelta(minutes=30)),
                models.ReportDispatch(kind=part_report.KIND, period_key="MANUAL-new", status="SENDING",
                                      recipients="x", attempts=1, updated_at=now - timedelta(minutes=2)),
            ])
            await db.commit()
            n = await part_report.expire_stale_manual(db, now)
        async with factory() as db:
            rows = {r.period_key: r.status for r in (await db.execute(select(models.ReportDispatch))).scalars()}
        return n, rows

    (n, rows), _ = run(go, monkeypatch)
    assert n == 1 and rows == {"MANUAL-old": "FAILED", "MANUAL-new": "SENDING"}


def test_xlsx_column_fits_long_part_number():
    long_pn = "MZ7LH480HAHQ0D3-DELL, HFS480G3H2X069N, 0J1TYJ"
    p = models.PartInventory(category="DISK", model="Dell 480GB SATA SSD", part_number=long_pn, qty=1, status="IN_STOCK")
    wb = load_workbook(io.BytesIO(part_report.build_xlsx([(p, None)], datetime.now(part_report.KST))))
    assert wb["품목별 수량"].column_dimensions["C"].width >= len(long_pn)
