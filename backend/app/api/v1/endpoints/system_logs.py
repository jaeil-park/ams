"""
app/api/v1/endpoints/system_logs.py — 시스템 오류/실패 로그 조회 API (ADMIN 전용)
"""

from datetime import date, datetime

from app.core.sorting import order_by_clause
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app import models, schemas
from app.core.deps import get_db, require_admin
from app.schemas.common import ResponseEnvelope, MetaSchema

router = APIRouter()


@router.get("", response_model=ResponseEnvelope[list[schemas.SystemLogOut]])
async def list_system_logs(
    page: int = Query(1, ge=1),
    limit: int = Query(30, ge=1, le=1000),
    level: str | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    sort: str | None = Query(None, description="정렬 필드"),
    order: Literal["asc", "desc"] = Query("asc"),
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(require_admin),
):
    """시스템 오류/실패 로그 목록 조회 (ADMIN 전용)"""
    skip = (page - 1) * limit

    query = select(models.SystemLog)
    count_query = select(func.count(models.SystemLog.id))

    if level:
        query = query.where(models.SystemLog.level == level)
        count_query = count_query.where(models.SystemLog.level == level)

    if date_from:
        query = query.where(models.SystemLog.created_at >= date_from)
        count_query = count_query.where(models.SystemLog.created_at >= date_from)

    if date_to:
        end_dt = datetime.combine(date_to, datetime.max.time())
        query = query.where(models.SystemLog.created_at <= end_dt)
        count_query = count_query.where(models.SystemLog.created_at <= end_dt)

    L = models.SystemLog
    fields = {"created_at": L.created_at, "level": L.level, "status_code": L.status_code,
              "path": L.path, "user_email": L.user_email, "message": L.message}
    query = query.order_by(*order_by_clause(
        sort, order, fields, default=[L.created_at.desc()], tiebreak=[L.created_at.desc(), L.id.desc()],
    )).offset(skip).limit(limit)

    result = await db.execute(query)
    logs = result.scalars().all()

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    total_pages = (total + limit - 1) // limit

    return ResponseEnvelope(
        data=logs,
        meta=MetaSchema(total=total, page=page, limit=limit, total_pages=total_pages),
    )
