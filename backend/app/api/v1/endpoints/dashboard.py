"""
app/api/v1/endpoints/dashboard.py — 대시보드 통계 및 KPI API
"""

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import extract, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app import models
from app.core.config import settings
from app.core.deps import get_db, get_current_user
from app.schemas.common import ResponseEnvelope
from app.services import mailer, part_report
from app.services.completion_check import evaluate_manual
from app.services.dell_warranty import dell_service

router = APIRouter()


@router.get("/kpi")
async def get_dashboard_kpi(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    [대시보드 KPI 조회]
    - 입고 대기(재고) 서버 수
    - 납품 예정 프로젝트 수
    - 현재 진행중인 프로젝트 수
    - 납품 완료 프로젝트 수
    """
    # 1. 재고 상태인 서버 개수
    stock_srv_query = select(func.count(models.ServerInventory.id)).where(
        models.ServerInventory.status == "IN_STOCK",
        models.ServerInventory.is_deleted == False
    )
    stock_srv_res = await db.execute(stock_srv_query)
    stock_srv_count = stock_srv_res.scalar() or 0
    
    # 2. WAITING 상태 프로젝트 수
    waiting_proj_query = select(func.count(models.Project.id)).where(
        models.Project.status == "WAITING",
        models.Project.is_deleted == False
    )
    waiting_proj_res = await db.execute(waiting_proj_query)
    waiting_proj_count = waiting_proj_res.scalar() or 0
    
    # 3. IN_PROGRESS 상태 프로젝트 수
    progress_proj_query = select(func.count(models.Project.id)).where(
        models.Project.status == "IN_PROGRESS",
        models.Project.is_deleted == False
    )
    progress_proj_res = await db.execute(progress_proj_query)
    progress_proj_count = progress_proj_res.scalar() or 0
    
    # 4. COMPLETED 상태 프로젝트 수
    completed_proj_query = select(func.count(models.Project.id)).where(
        models.Project.status == "COMPLETED",
        models.Project.is_deleted == False
    )
    completed_proj_res = await db.execute(completed_proj_query)
    completed_proj_count = completed_proj_res.scalar() or 0
    
    return ResponseEnvelope(data={
        "in_stock_servers": stock_srv_count,
        "waiting_projects": waiting_proj_count,
        "in_progress_projects": progress_proj_count,
        "completed_projects": completed_proj_count
    })


@router.get("/customer-delivery")
async def get_customer_delivery_summary(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """[대시보드 차트] 고객사별 납품 장비 대수 현황 통계"""
    # 고객사별, 서버의 status별 개수 group by
    query = (
        select(
            models.Customer.name.label("customer_name"),
            models.ServerInventory.status.label("status"),
            func.count(models.ServerInventory.id).label("count")
        )
        .join(models.Project, models.Project.id == models.ServerInventory.project_id)
        .join(models.Customer, models.Customer.id == models.Project.customer_id)
        .where(
            models.ServerInventory.is_deleted == False,
            models.Project.is_deleted == False,
            models.Customer.is_deleted == False
        )
        .group_by(models.Customer.name, models.ServerInventory.status)
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    # 프론트엔드가 차트 그리기 편하도록 포맷 가공
    summary = {}
    for r in rows:
        c_name = r.customer_name
        status_label = r.status
        count_val = r.count
        
        if c_name not in summary:
            summary[c_name] = {}
        summary[c_name][status_label] = count_val
        
    formatted_data = []
    for customer, statuses in summary.items():
        formatted_data.append({
            "customer": customer,
            "statuses": statuses
        })
        
    return ResponseEnvelope(data=formatted_data)


@router.get("/parts-summary")
async def get_parts_summary(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    [대시보드 차트] 파트 구분(카테고리)별 재고 수량 도넛 차트 통계
    - 모델 단위로 쪼개면 항목이 수십 개로 늘어나 도넛이 읽히지 않으므로 카테고리로 묶는다.
    - 카테고리가 비어 있는 레코드는 '미분류'로 집계한다.
    """
    query = (
        select(
            models.PartInventory.category.label("category"),
            func.sum(models.PartInventory.qty).label("total_qty"),
            func.count(models.PartInventory.id).label("item_count"),
        )
        .where(models.PartInventory.is_deleted == False)
        .group_by(models.PartInventory.category)
    )

    result = await db.execute(query)
    rows = result.all()

    formatted_data = [
        {
            "category": r.category or "미분류",
            "qty": int(r.total_qty or 0),
            "item_count": int(r.item_count or 0),
        }
        for r in rows
    ]
    formatted_data.sort(key=lambda x: x["qty"], reverse=True)
    return ResponseEnvelope(data=formatted_data)


# ─── 관제형 대시보드 (v2.2) ───────────────────────────────────────────────────

def _project_month_date():
    """프로젝트 기준일: 납품일정, 비어 있으면 등록일 (프로젝트 연도 필터와 같은 규칙)"""
    return func.coalesce(models.Project.scheduled_date, func.date(models.Project.created_at))


def _event_summary(after: dict | None, before: dict | None) -> str:
    data = after or before or {}
    for key in ("name", "model", "serial_tag", "po_number", "period_key", "email", "code"):
        if data.get(key):
            return str(data[key])
    return ""


@router.get("/overview")
async def get_dashboard_overview(
    year: int | None = Query(None, ge=2000, le=2100),
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    관제형 대시보드 한 번에 조회
    - monthly: 월별 납품 서버(프로젝트 납품일정 기준) · 파트 출고 수량 · 프로젝트 완료 건수
    - server_status: 서버 상태별 대수 / parts_total: 파트 총 보유 수량
    - warranty: 90일 안에 만료되는 서버 (서버별 가장 늦은 종료일 기준)
    - in_progress: 진행중 프로젝트 (체크리스트 진척)
    - events: 최근 작업 기록 (감사 로그)
    """
    today = date.today()
    year = year or today.year
    pd = _project_month_date()

    # 월별 납품 서버
    monthly = {m: {"month": m, "servers": 0, "parts_out": 0, "projects_completed": 0} for m in range(1, 13)}
    rows = (await db.execute(
        select(extract("month", pd), func.count(models.ServerInventory.id))
        .join(models.Project, models.Project.id == models.ServerInventory.project_id)
        .where(models.ServerInventory.is_deleted == False, models.Project.is_deleted == False,  # noqa: E712
               extract("year", pd) == year)
        .group_by(extract("month", pd))
    )).all()
    for m, c in rows:
        monthly[int(m)]["servers"] = int(c or 0)

    # 월별 파트 출고
    rows = (await db.execute(
        select(extract("month", models.PartUsage.used_date), func.sum(models.PartUsage.qty))
        .where(extract("year", models.PartUsage.used_date) == year)
        .group_by(extract("month", models.PartUsage.used_date))
    )).all()
    for m, q in rows:
        monthly[int(m)]["parts_out"] = int(q or 0)

    # 월별 프로젝트 완료
    done = func.date(models.Project.completed_at)
    rows = (await db.execute(
        select(extract("month", done), func.count(models.Project.id))
        .where(models.Project.is_deleted == False, models.Project.status == "COMPLETED",  # noqa: E712
               models.Project.completed_at.is_not(None), extract("year", done) == year)
        .group_by(extract("month", done))
    )).all()
    for m, c in rows:
        monthly[int(m)]["projects_completed"] = int(c or 0)

    # 서버 상태 분포
    server_status = {s: int(c) for s, c in (await db.execute(
        select(models.ServerInventory.status, func.count(models.ServerInventory.id))
        .where(models.ServerInventory.is_deleted == False)  # noqa: E712
        .group_by(models.ServerInventory.status)
    )).all()}

    parts_total = int((await db.execute(
        select(func.coalesce(func.sum(models.PartInventory.qty), 0))
        .where(models.PartInventory.is_deleted == False)  # noqa: E712
    )).scalar() or 0)

    # 워런티 만료 임박 (90일)
    end = func.max(models.Warranty.end_date).label("end_date")
    sub = (
        select(models.Warranty.server_id, end)
        .group_by(models.Warranty.server_id)
        .subquery()
    )
    w_rows = (await db.execute(
        select(models.ServerInventory.id, models.ServerInventory.serial_tag, models.ServerInventory.model,
               sub.c.end_date, models.Customer.name, models.Project.name)
        .join(sub, sub.c.server_id == models.ServerInventory.id)
        .outerjoin(models.Project, models.Project.id == models.ServerInventory.project_id)
        .outerjoin(models.Customer, models.Customer.id == models.Project.customer_id)
        .where(models.ServerInventory.is_deleted == False,  # noqa: E712
               sub.c.end_date >= today, sub.c.end_date <= today + timedelta(days=90))
        .order_by(sub.c.end_date)
    )).all()
    warranty_items = [{
        "server_id": sid, "serial_tag": tag, "model": model,
        "end_date": end_date.isoformat(), "days_left": (end_date - today).days,
        "customer": cust, "project": proj,
    } for sid, tag, model, end_date, cust, proj in w_rows]

    # 진행중 프로젝트
    p_rows = (await db.execute(
        select(models.Project, models.Customer.name)
        .join(models.Customer, models.Customer.id == models.Project.customer_id)
        .where(models.Project.is_deleted == False, models.Project.status == "IN_PROGRESS")  # noqa: E712
        .order_by(models.Project.scheduled_date.asc().nulls_last(), models.Project.id.desc())
        .limit(6)
    )).all()
    in_progress = []
    for p, cust in p_rows:
        manual = evaluate_manual(p.completion_checklist)
        in_progress.append({
            "id": p.id, "name": p.name, "po_number": p.po_number, "customer": cust,
            "scheduled_date": p.scheduled_date.isoformat() if p.scheduled_date else None,
            "days_left": (p.scheduled_date - today).days if p.scheduled_date else None,
            "checklist_done": sum(1 for m in manual if m["checked"]), "checklist_total": len(manual),
        })

    # 최근 작업 기록
    e_rows = (await db.execute(
        select(models.AuditLog, models.User.name)
        .outerjoin(models.User, models.User.id == models.AuditLog.user_id)
        .order_by(models.AuditLog.id.desc())
        .limit(8)
    )).all()
    events = [{
        "id": e.id, "at": e.created_at.isoformat() if e.created_at else None,
        "action": e.action, "resource_type": e.resource_type, "resource_id": e.resource_id,
        "summary": _event_summary(e.after, e.before), "user": uname or "시스템",
    } for e, uname in e_rows]

    completed_year = int((await db.execute(
        select(func.count(models.Project.id))
        .where(models.Project.is_deleted == False, models.Project.status == "COMPLETED",  # noqa: E712
               extract("year", pd) == year)
    )).scalar() or 0)

    return ResponseEnvelope(data={
        "year": year,
        "monthly": list(monthly.values()),
        "server_status": server_status,
        "parts_total": parts_total,
        "completed_year": completed_year,
        "warranty": {
            "d30": sum(1 for w in warranty_items if w["days_left"] <= 30),
            "d90": len(warranty_items),
            "items": warranty_items[:8],
        },
        "in_progress": in_progress,
        "events": events,
    })


@router.get("/health")
async def get_system_health(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    상단 상태 표시등: 각 항목 state = OK / WARN / ERROR / OFF(설정 안 함)
    - DB, Dell API(키), HPE 작업자, 메일(SMTP)
    """
    items = []
    try:
        await db.execute(text("SELECT 1"))
        items.append({"key": "DB", "label": "DB", "state": "OK", "message": "응답 정상"})
    except Exception as e:  # noqa: BLE001
        items.append({"key": "DB", "label": "DB", "state": "ERROR", "message": str(e)[:200]})

    items.append({
        "key": "DELL", "label": "Dell API",
        "state": "OK" if dell_service.configured else "OFF",
        "message": "TechDirect API 자동 조회" if dell_service.configured else "API 키 없음 (확장 프로그램 대기)",
    })

    hpe = (await db.execute(
        select(models.WarrantyWorkerStatus).where(models.WarrantyWorkerStatus.name == "HPE")
    )).scalar_one_or_none()
    if hpe is None:
        items.append({"key": "HPE", "label": "HPE 작업자", "state": "OFF", "message": "작업자 기록 없음"})
    else:
        last = hpe.last_seen if hpe.last_seen.tzinfo else hpe.last_seen.replace(tzinfo=timezone.utc)
        stale = (datetime.now(timezone.utc) - last).total_seconds() > settings.WARRANTY_WORKER_STALE_SEC
        state = "ERROR" if stale or hpe.state == "ERROR" else ("WARN" if hpe.state == "LOGIN_REQUIRED" else "OK")
        label = {"LOGIN_REQUIRED": "HPE 재로그인"}.get(hpe.state, "HPE 작업자")
        items.append({"key": "HPE", "label": label, "state": state,
                      "message": "작업자 응답 없음" if stale else (hpe.message or hpe.state)})

    items.append({
        "key": "MAIL", "label": "메일",
        "state": "OK" if mailer.is_configured() else "OFF",
        "message": f"다음 재고 보고 {part_report.next_scheduled(datetime.now(timezone.utc)):%m-%d %H:%M}"
        if mailer.is_configured() else "SMTP 설정 없음",
    })

    overall = "ERROR" if any(i["state"] == "ERROR" for i in items) else (
        "WARN" if any(i["state"] == "WARN" for i in items) else "OK")
    return ResponseEnvelope(data={"overall": overall, "items": items,
                                  "server_time": datetime.now(timezone.utc).isoformat()})
