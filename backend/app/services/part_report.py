"""
app/services/part_report.py — 분기 파트 재고 보고서 (xlsx) 생성·메일 발송

- 발송 시점: 3·6·9·12월 마지막 금요일, PART_REPORT_HOUR 시(한국 시간) 이후 1회
  서버가 그날 꺼져 있었으면 그 뒤 6일 안에 켜질 때 늦게라도 한 번 보낸다.
- 집계 범위: 삭제되지 않은 파트 전체 (상태 IN_STOCK·RMA 등 모두, 상태별 열로 나눔)
- 중복 방지: report_dispatches (kind, period_key) 유일 제약. backend worker 가 여럿이어도 먼저 행을 만든 쪽만 보낸다.
- 실패하면 FAILED 로 남기고 RETRY_GAP 뒤 PART_REPORT_MAX_ATTEMPTS 회까지 다시 시도한다.
"""

from __future__ import annotations

import asyncio
import io
import logging
from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import models
from app.core.config import settings
from app.db.session import async_session
from app.services import mailer

logger = logging.getLogger(__name__)

KST = timezone(timedelta(hours=9))  # 한국은 서머타임이 없어 고정 오프셋으로 충분하다
KIND = "PART_STOCK"
QUARTER_END_MONTHS = (3, 6, 9, 12)
CATCH_UP_DAYS = 6
RETRY_GAP = timedelta(minutes=30)

STATUS_LABELS = {"IN_STOCK": "재고", "RMA": "RMA"}
STATUS_ORDER = ["IN_STOCK", "RMA"]


# ─── 발송 일정 ──────────────────────────────────────────────────────────────────

def last_friday(year: int, month: int) -> date:
    last = date(year, month, monthrange(year, month)[1])
    return last - timedelta(days=(last.weekday() - 4) % 7)


def quarter_of(d: date) -> int:
    return (d.month - 1) // 3 + 1


def period_key(year: int, quarter: int) -> str:
    return f"{year}Q{quarter}"


def due_period(now: datetime) -> str | None:
    """지금 보내야 할 정기 보고의 period_key. 발송 기간이 아니면 None."""
    now = now.astimezone(KST)
    today = now.date()
    # 이번 분기와 직전 분기 (12월 말 금요일 → 1월 초 늦은 발송 대비)
    y, q = today.year, quarter_of(today)
    candidates = [(y, q), (y - 1, 4) if q == 1 else (y, q - 1)]
    for cy, cq in candidates:
        lf = last_friday(cy, QUARTER_END_MONTHS[cq - 1])
        delta = (today - lf).days
        if delta < 0 or delta > CATCH_UP_DAYS:
            continue
        if delta == 0 and now.hour < settings.PART_REPORT_HOUR:
            return None
        return period_key(cy, cq)
    return None


def next_scheduled(now: datetime) -> datetime:
    """다음 정기 발송 예정 시각 (화면 표시용)."""
    now = now.astimezone(KST)
    y = now.year
    for year in (y, y + 1):
        for m in QUARTER_END_MONTHS:
            lf = last_friday(year, m)
            at = datetime(lf.year, lf.month, lf.day, settings.PART_REPORT_HOUR, tzinfo=KST)
            if at > now:
                return at
    raise RuntimeError("unreachable")


# ─── 보고서 생성 ────────────────────────────────────────────────────────────────

async def load_parts(db: AsyncSession) -> list[tuple[models.PartInventory, str | None]]:
    rows = (await db.execute(
        select(models.PartInventory, models.Project.name)
        .outerjoin(models.Project, models.Project.id == models.PartInventory.project_id)
        .where(models.PartInventory.is_deleted == False)  # noqa: E712
        .order_by(models.PartInventory.category, models.PartInventory.model, models.PartInventory.part_number)
    )).all()
    return [(p, name) for p, name in rows]


def _status_columns(statuses: set[str]) -> list[str]:
    return [s for s in STATUS_ORDER if s in statuses] + sorted(statuses - set(STATUS_ORDER))


def summarize(parts: list[models.PartInventory]) -> tuple[list[str], list[dict]]:
    """품목(구분·모델·파트넘버)별 상태별 수량. 반환: (상태 열 목록, 행 목록)"""
    statuses = {p.status or "UNKNOWN" for p in parts}
    cols = _status_columns(statuses)
    groups: dict[tuple, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for p in parts:
        key = ((p.category or "").strip(), (p.model or "").strip(), (p.part_number or "").strip())
        groups[key][p.status or "UNKNOWN"] += p.qty or 0
    rows = []
    for (cat, model, pn), by_status in sorted(groups.items(), key=lambda kv: tuple(x.lower() for x in kv[0])):
        rows.append({
            "category": cat, "model": model, "part_number": pn,
            "by_status": {s: by_status.get(s, 0) for s in cols},
            "total": sum(by_status.values()),
        })
    return cols, rows


_HEADER_FILL = PatternFill("solid", fgColor="1E3A5F")
_HEADER_FONT = Font(bold=True, color="FFFFFF")
_TOTAL_FILL = PatternFill("solid", fgColor="E2E8F0")
_THIN = Side(style="thin", color="CBD5E1")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)


def _text_width(v) -> int:
    """엑셀 열 폭 계산용 글자 폭. 한글 등 전각 문자는 2칸으로 센다."""
    if v is None:
        return 0
    text = v.strftime("%Y-%m-%d") if isinstance(v, (date, datetime)) else str(v)
    return sum(2 if ord(ch) > 0x2E7F else 1 for ch in text)


def _write_table(ws, title: str, headers: list[str], rows: list[list], widths: list[int], number_cols: set[int]) -> int:
    ws.append([title])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    header_row = ws.max_row + 1
    ws.append(headers)
    for i, _ in enumerate(headers, 1):
        c = ws.cell(row=header_row, column=i)
        c.fill, c.font, c.border = _HEADER_FILL, _HEADER_FONT, _BORDER
        c.alignment = Alignment(horizontal="center", vertical="center")
    for r in rows:
        ws.append(r)
        for i in range(1, len(headers) + 1):
            c = ws.cell(row=ws.max_row, column=i)
            c.border = _BORDER
            if i in number_cols:
                c.alignment = Alignment(horizontal="right")
                c.number_format = "#,##0"
    for i, w in enumerate(widths, 1):
        longest = max((_text_width(r[i - 1]) for r in rows if i - 1 < len(r)), default=0)
        ws.column_dimensions[get_column_letter(i)].width = min(max(w, longest + 2), 60)
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    if rows:
        ws.auto_filter.ref = f"A{header_row}:{get_column_letter(len(headers))}{ws.max_row}"
    return header_row


def build_xlsx(parts: list[tuple[models.PartInventory, str | None]], generated_at: datetime) -> bytes:
    stamp = generated_at.astimezone(KST).strftime("%Y-%m-%d %H:%M")
    only_parts = [p for p, _ in parts]
    cols, summary = summarize(only_parts)

    wb = Workbook()

    # 시트 1: 품목별 수량
    ws = wb.active
    ws.title = "품목별 수량"
    headers = ["구분", "부품 모델명", "파트넘버"] + [STATUS_LABELS.get(s, s) for s in cols] + ["합계"]
    rows = [[r["category"], r["model"], r["part_number"]] + [r["by_status"][s] for s in cols] + [r["total"]]
            for r in summary]
    nums = set(range(4, len(headers) + 1))
    _write_table(ws, f"파트 재고 품목별 수량 ({stamp} 기준)", headers, rows,
                 [12, 40, 28] + [10] * len(cols) + [10], nums)
    if rows:
        totals = ["합계", f"{len(rows)}개 품목", ""] + [sum(r["by_status"][s] for r in summary) for s in cols] \
            + [sum(r["total"] for r in summary)]
        ws.append(totals)
        for i in range(1, len(headers) + 1):
            c = ws.cell(row=ws.max_row, column=i)
            c.fill, c.font, c.border = _TOTAL_FILL, Font(bold=True), _BORDER
            if i in nums:
                c.number_format = "#,##0"

    # 시트 2: 상세 목록
    ws2 = wb.create_sheet("상세 목록")
    headers2 = ["구분", "부품 모델명", "파트넘버", "수량", "상태", "보관 위치", "할당 프로젝트", "구매일자", "워런티 종료", "비고"]
    rows2 = [[
        p.category, p.model, p.part_number or "", p.qty, STATUS_LABELS.get(p.status, p.status),
        p.location or "", proj or "미할당", p.purchase_date, p.warranty_end, p.notes or "",
    ] for p, proj in parts]
    _write_table(ws2, f"파트 재고 상세 목록 ({stamp} 기준)", headers2, rows2,
                 [12, 40, 28, 8, 10, 28, 30, 12, 12, 40], {4})
    for row in ws2.iter_rows(min_row=4, min_col=8, max_col=9):
        for c in row:
            c.number_format = "yyyy-mm-dd"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def report_filename(generated_at: datetime, key: str | None = None) -> str:
    d = generated_at.astimezone(KST)
    tag = key if key and not key.startswith("MANUAL") else d.strftime("%Y%m%d")
    return f"AMS_파트재고_{tag}.xlsx"


def mail_subject(generated_at: datetime, key: str | None) -> str:
    d = generated_at.astimezone(KST)
    if key and not key.startswith("MANUAL"):
        return f"[AMS] {key[:4]}년 {key[-1]}분기 파트 재고 현황 ({d:%Y-%m-%d} 기준)"
    return f"[AMS] 파트 재고 현황 ({d:%Y-%m-%d %H:%M} 기준)"


def mail_body(generated_at: datetime, item_rows: int, total_qty: int) -> str:
    d = generated_at.astimezone(KST)
    url = settings.APP_PUBLIC_URL or settings.FRONTEND_URL
    return (
        f"안녕하세요. AMS 파트 재고 현황을 보내드립니다.\n\n"
        f"- 기준 시각: {d:%Y-%m-%d %H:%M} (KST)\n"
        f"- 품목 수: {item_rows}개 (구분·모델·파트넘버 기준)\n"
        f"- 전체 수량: {total_qty:,}개 (재고·RMA 등 모든 상태 포함)\n\n"
        f"첨부 엑셀의 '품목별 수량' 시트에 상태별 합계가, '상세 목록' 시트에 보관 위치·할당 프로젝트가 있습니다.\n"
        f"AMS 바로가기: {url}\n\n"
        f"※ 이 메일은 AMS에서 자동 발송되었습니다."
    )


# ─── 발송 ──────────────────────────────────────────────────────────────────────

async def _build_and_send(db: AsyncSession, key: str | None, now: datetime) -> int:
    parts = await load_parts(db)
    content = build_xlsx(parts, now)
    _, summary = summarize([p for p, _ in parts])
    total = sum(r["total"] for r in summary)
    await mailer.send_mail(
        to=mailer.parse_recipients(settings.PART_REPORT_TO),
        subject=mail_subject(now, key),
        body=mail_body(now, len(summary), total),
        attachments=[mailer.Attachment(report_filename(now, key), content)],
    )
    return len(summary)


async def _finish(db: AsyncSession, dispatch_id: int, now: datetime, *, ok: bool, count: int = 0,
                  error: str | None = None) -> None:
    d = await db.get(models.ReportDispatch, dispatch_id)
    d.updated_at = now  # 재시도 간격 계산 기준 (발송 확인 시각과 같은 시계를 쓴다)
    d.status = "SENT" if ok else "FAILED"
    d.item_count = count
    d.error = None if ok else (error or "")[:1000]
    d.sent_at = now if ok else None
    await db.commit()


async def _claim(db: AsyncSession, key: str, now: datetime) -> int | None:
    """이 period 의 발송권을 얻으면 dispatch id, 아니면 None."""
    existing = (await db.execute(
        select(models.ReportDispatch).where(models.ReportDispatch.kind == KIND,
                                            models.ReportDispatch.period_key == key)
    )).scalar_one_or_none()

    if existing is None:
        d = models.ReportDispatch(kind=KIND, period_key=key, status="SENDING",
                                  recipients=settings.PART_REPORT_TO[:500], attempts=1)
        db.add(d)
        try:
            await db.commit()
        except IntegrityError:  # 다른 worker 가 먼저 잡음
            await db.rollback()
            return None
        return d.id

    if existing.status == "SENT" or existing.attempts >= settings.PART_REPORT_MAX_ATTEMPTS:
        return None
    updated = existing.updated_at
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    # FAILED 는 재시도 간격 뒤, SENDING 은 발송 도중 컨테이너가 죽은 경우로 보고 같은 간격 뒤 다시 잡는다
    if now - updated < RETRY_GAP:
        return None
    res = await db.execute(
        update(models.ReportDispatch)
        .where(models.ReportDispatch.id == existing.id,
               models.ReportDispatch.attempts == existing.attempts,
               models.ReportDispatch.status == existing.status)
        .values(status="SENDING", attempts=existing.attempts + 1, updated_at=now)
    )
    await db.commit()
    return existing.id if res.rowcount == 1 else None


async def run_scheduled(now: datetime | None = None, session_factory=async_session) -> str | None:
    """정기 발송 확인 1회. 보냈으면 'SENT', 실패면 'FAILED', 할 일이 없으면 None."""
    if not settings.PART_REPORT_ENABLED or not mailer.is_configured():
        return None
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    key = due_period(now)
    if key is None:
        return None
    async with session_factory() as db:
        dispatch_id = await _claim(db, key, now)
        if dispatch_id is None:
            return None
        logger.info("분기 파트 재고 보고 발송 시작: %s", key)
        try:
            count = await _build_and_send(db, key, now)
        except Exception as e:  # noqa: BLE001 — 기록 후 재시도
            logger.exception("분기 파트 재고 보고 발송 실패: %s", key)
            await db.rollback()
            await _finish(db, dispatch_id, now, ok=False, error=str(e))
            return "FAILED"
        await _finish(db, dispatch_id, now, ok=True, count=count)
        return "SENT"


STALE_MANUAL_AFTER = timedelta(minutes=10)


async def expire_stale_manual(db: AsyncSession, now: datetime | None = None) -> int:
    """수동 발송이 SENDING 에 멈춘 기록(발송 도중 오류·재시작)을 FAILED 로 정리한다."""
    now = now or datetime.now(timezone.utc)
    res = await db.execute(
        update(models.ReportDispatch)
        .where(models.ReportDispatch.kind == KIND,
               models.ReportDispatch.period_key.like("MANUAL-%"),
               models.ReportDispatch.status == "SENDING",
               models.ReportDispatch.updated_at < now - STALE_MANUAL_AFTER)
        .values(status="FAILED", error="발송이 끝나지 않아 실패로 정리했습니다", updated_at=now)
    )
    if res.rowcount:
        await db.commit()
    return res.rowcount or 0


async def send_now(db: AsyncSession) -> models.ReportDispatch:
    """관리자 수동 발송 (테스트·임시 보고). 실패하면 FAILED 기록 후 예외를 올린다."""
    now = datetime.now(timezone.utc)
    key = "MANUAL-" + now.astimezone(KST).strftime("%Y%m%dT%H%M%S")
    d = models.ReportDispatch(kind=KIND, period_key=key, status="SENDING",
                              recipients=settings.PART_REPORT_TO[:500], attempts=1)
    db.add(d)
    await db.commit()
    dispatch_id = d.id  # rollback 뒤에는 d 의 속성을 읽을 수 없으므로 미리 잡아 둔다
    try:
        count = await _build_and_send(db, key, now)
    except Exception as e:
        logger.exception("파트 재고 보고 수동 발송 실패: %s", key)
        await db.rollback()
        await _finish(db, dispatch_id, now, ok=False, error=str(e))
        raise
    await _finish(db, dispatch_id, now, ok=True, count=count)
    return await db.get(models.ReportDispatch, dispatch_id)


async def scheduler_loop(stop: asyncio.Event) -> None:
    """backend lifespan 에서 띄우는 백그라운드 루프."""
    logger.info("분기 파트 재고 보고 스케줄러 시작 (메일 설정: %s)", "있음" if mailer.is_configured() else "없음")
    while not stop.is_set():
        try:
            await run_scheduled()
        except Exception:  # noqa: BLE001 — 루프는 죽지 않는다
            logger.exception("파트 재고 보고 스케줄러 오류")
        try:
            await asyncio.wait_for(stop.wait(), timeout=settings.PART_REPORT_CHECK_SEC)
        except asyncio.TimeoutError:
            pass
