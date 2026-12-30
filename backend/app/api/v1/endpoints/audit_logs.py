"""
app/api/v1/endpoints/audit_logs.py — 감사 로그 조회 API (ADMIN 전용)
"""

from app.core.sorting import order_by_clause
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date

from app import models, schemas
from app.core.deps import get_db, require_admin
from app.schemas.common import ResponseEnvelope, MetaSchema

router = APIRouter()


def _label_from_record(log: models.AuditLog) -> str | None:
    """기록에 남은 값으로 만든 대상 이름 (이미 지워진 자원이나 일괄 작업)"""
    data = {**(log.before or {}), **(log.after or {})}
    serials = data.get("serials")
    if isinstance(serials, list) and serials:
        return f"{serials[0]} 외 {len(serials) - 1}건" if len(serials) > 1 else str(serials[0])
    for key in ("name", "serial_tag", "filename", "model", "recipients"):
        if data.get(key):
            return str(data[key])
    return None


async def _attach_labels(db: AsyncSession, logs) -> None:
    """작업자 이름과 대상 이름을 채운다. 건별 조회 대신 종류별로 id 를 모아 한 번에 읽는다."""
    S, P, J, C = models.ServerInventory, models.PartInventory, models.Project, models.Customer
    sources = {"SERVER": (S.id, S.serial_tag), "WARRANTY": (S.id, S.serial_tag), "PART": (P.id, P.model),
               "PROJECT": (J.id, J.name), "CUSTOMER": (C.id, C.name)}
    names: dict[str, dict[int, str]] = {}
    for kind, (id_col, name_col) in sources.items():
        ids = {l.resource_id for l in logs if l.resource_type == kind and l.resource_id}
        if ids:
            names[kind] = dict((await db.execute(select(id_col, name_col).where(id_col.in_(ids)))).tuples().all())
    user_ids = {l.user_id for l in logs if l.user_id}
    users = {}
    if user_ids:
        users = dict((await db.execute(
            select(models.User.id, models.User.name).where(models.User.id.in_(user_ids)))).tuples().all())
    for log in logs:
        log.user_name = users.get(log.user_id)
        log.resource_label = names.get(log.resource_type, {}).get(log.resource_id) or _label_from_record(log)


@router.get("", response_model=ResponseEnvelope[list[schemas.AuditLogOut]])
async def list_audit_logs(
    page: int = Query(1, ge=1),
    limit: int = Query(30, ge=1, le=1000),
    user_id: int | None = Query(None),
    resource_type: str | None = Query(None),
    action: str | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    sort: str | None = Query(None, description="정렬 필드"),
    order: Literal["asc", "desc"] = Query("asc"),
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(require_admin),
):
    """감사 로그 목록 조회 (ADMIN 전용)"""
    skip = (page - 1) * limit

    query = select(models.AuditLog)
    count_query = select(func.count(models.AuditLog.id))

    if user_id is not None:
        query = query.where(models.AuditLog.user_id == user_id)
        count_query = count_query.where(models.AuditLog.user_id == user_id)

    if resource_type:
        query = query.where(models.AuditLog.resource_type == resource_type)
        count_query = count_query.where(models.AuditLog.resource_type == resource_type)

    if action:
        query = query.where(models.AuditLog.action == action)
        count_query = count_query.where(models.AuditLog.action == action)

    if date_from:
        query = query.where(models.AuditLog.created_at >= date_from)
        count_query = count_query.where(models.AuditLog.created_at >= date_from)

    if date_to:
        from datetime import datetime, timedelta
        end_dt = datetime.combine(date_to, datetime.max.time())
        query = query.where(models.AuditLog.created_at <= end_dt)
        count_query = count_query.where(models.AuditLog.created_at <= end_dt)

    L = models.AuditLog
    fields = {"created_at": L.created_at, "action": L.action, "resource_type": L.resource_type,
              "resource_id": L.resource_id}
    query = query.order_by(*order_by_clause(
        sort, order, fields, default=[L.created_at.desc()], tiebreak=[L.created_at.desc(), L.id.desc()],
    )).offset(skip).limit(limit)

    result = await db.execute(query)
    logs = result.scalars().all()
    await _attach_labels(db, logs)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    total_pages = (total + limit - 1) // limit

    return ResponseEnvelope(
        data=logs,
        meta=MetaSchema(total=total, page=page, limit=limit, total_pages=total_pages),
    )
