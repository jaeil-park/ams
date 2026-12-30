"""
app/api/v1/endpoints/parts.py — 부품(파트) 재고 및 사용이력 API
- 일반 파트 정보 조회, 신규 파트 추가, 파트 출고/사용 내역(Usage) 등록을 지원합니다.
- 파트 수량 강제 수정(ADMIN 승인 워크플로우 연동)을 지원합니다.
"""

from datetime import date, datetime, timezone
from urllib.parse import quote

from app.core.sorting import order_by_clause
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud, models, schemas
from app.core.deps import get_db, get_current_user, require_admin
from app.schemas.common import ResponseEnvelope, MetaSchema
from app.core.config import settings
from app.services import mailer, part_report
from app.services.audit import log_action, snapshot
from app.services.notifier import notify_approval_requested
from app.services.po_link import normalize_po

router = APIRouter()

# 목록 정렬 허용 열 (화면 열 key → DB 컬럼). 그 밖의 값은 무시하고 기본 정렬
PART_SORT_FIELDS = {
    "category": models.PartInventory.category,
    "model": models.PartInventory.model,
    "part_number": models.PartInventory.part_number,
    "qty": models.PartInventory.qty,
    "status": models.PartInventory.status,
    "location": models.PartInventory.location,
    "purchase_date": models.PartInventory.purchase_date,
    "created_at": models.PartInventory.created_at,
}


@router.get("", response_model=ResponseEnvelope[list[schemas.part.PartInventoryOut]])
async def list_parts(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=1000),
    search: str | None = Query(None),
    sort: str | None = Query(None, description="정렬 열: " + ", ".join(PART_SORT_FIELDS)),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """파트 재고 목록 조회 (sort 를 주면 해당 열 기준 정렬, 없으면 최근 등록순)"""
    skip = (page - 1) * limit
    
    query = select(models.PartInventory).where(models.PartInventory.is_deleted == False)
    count_query = select(func.count(models.PartInventory.id)).where(models.PartInventory.is_deleted == False)
    
    if search:
        search_filter = (
            models.PartInventory.model.ilike(f"%{search}%")
            | models.PartInventory.location.ilike(f"%{search}%")
            | models.PartInventory.category.ilike(f"%{search}%")
            | models.PartInventory.part_number.ilike(f"%{search}%")
        )
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)
        
    sort_col = PART_SORT_FIELDS.get(sort or "")
    if sort_col is not None:
        primary = sort_col.desc() if order == "desc" else sort_col.asc()
        # 같은 값끼리는 모델명 → id 순으로 고정해서 페이지를 넘겨도 순서가 흔들리지 않게 한다
        query = query.order_by(primary.nulls_last(), models.PartInventory.model.asc(), models.PartInventory.id.asc())
    else:
        query = query.order_by(models.PartInventory.created_at.desc(), models.PartInventory.id.desc())
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    parts = result.scalars().all()
    
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    total_pages = (total + limit - 1) // limit
    
    return ResponseEnvelope(
        data=parts,
        meta=MetaSchema(
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages
        )
    )


@router.post("", response_model=ResponseEnvelope[schemas.part.PartInventoryOut], status_code=status.HTTP_201_CREATED)
async def create_part(
    obj_in: schemas.part.PartInventoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """신규 파트 추가 (워런티 자동 계산: 구매일 + 365일)"""
    if obj_in.purchase_date and not obj_in.warranty_end:
        # 비즈니스 로직 §3: 파트 워런티 자동 계산 (구매일 + 365일)
        from datetime import timedelta
        obj_in.warranty_end = obj_in.purchase_date + timedelta(days=365)
        
    new_part = await crud.part_inventory.create(db, obj_in=obj_in)
    await log_action(
        db,
        user_id=current_user.id,
        action="CREATE",
        resource_type="PART",
        resource_id=new_part.id,
        after={"model": new_part.model, "category": new_part.category, "qty": new_part.qty},
    )
    return ResponseEnvelope(data=new_part)


@router.get("/categories", response_model=ResponseEnvelope[list[str]])
async def list_part_categories(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """현재 사용 중인 파트 카테고리 목록 조회 (직접 입력으로 추가된 값 포함)"""
    result = await db.execute(
        select(models.PartInventory.category)
        .where(models.PartInventory.is_deleted == False)
        .distinct()
    )
    categories = sorted({c for c in result.scalars().all() if c})
    return ResponseEnvelope(data=categories)


# ─── 파트 재고 보고서 (xlsx) ──────────────────────────────────────────────────

@router.get("/report/xlsx")
async def download_part_report(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """현재 파트 재고 보고서 엑셀 다운로드 (분기 메일 첨부와 같은 파일)"""
    now = datetime.now(timezone.utc)
    content = part_report.build_xlsx(await part_report.load_parts(db), now)
    filename = part_report.report_filename(now)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )


@router.get("/report/status")
async def part_report_status(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(require_admin),
):
    """분기 보고 메일 설정·다음 발송 예정·최근 발송 기록 (관리자)"""
    await part_report.expire_stale_manual(db)
    recent = (await db.execute(
        select(models.ReportDispatch)
        .where(models.ReportDispatch.kind == part_report.KIND)
        .order_by(models.ReportDispatch.id.desc())
        .limit(5)
    )).scalars().all()
    return ResponseEnvelope(data={
        "enabled": settings.PART_REPORT_ENABLED,
        "smtp_configured": mailer.is_configured(),
        "recipients": mailer.parse_recipients(settings.PART_REPORT_TO),
        "next_scheduled_at": part_report.next_scheduled(datetime.now(timezone.utc)).isoformat(),
        "recent": [{
            "period_key": d.period_key, "status": d.status, "attempts": d.attempts,
            "item_count": d.item_count, "error": d.error,
            "sent_at": d.sent_at.isoformat() if d.sent_at else None,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        } for d in recent],
    })


@router.post("/report/send")
async def send_part_report_now(
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(require_admin),
):
    """파트 재고 보고 메일 지금 발송 (관리자, 테스트·임시 보고용)"""
    if not mailer.is_configured():
        raise HTTPException(status_code=400, detail="메일 서버(SMTP) 설정이 없습니다. Portainer 환경변수를 확인하세요.")
    try:
        d = await part_report.send_now(db)
    except Exception as e:  # noqa: BLE001 — SMTP 오류 내용을 관리자에게 보여준다
        raise HTTPException(status_code=502, detail=f"메일 발송 실패: {e}"[:500])
    await log_action(
        db, user_id=current_user.id, action="SEND", resource_type="PART_REPORT", resource_id=d.id,
        after={"period_key": d.period_key, "recipients": d.recipients, "item_count": d.item_count},
    )
    return ResponseEnvelope(data={"period_key": d.period_key, "item_count": d.item_count,
                                  "recipients": mailer.parse_recipients(d.recipients)})


@router.get("/usage-history", response_model=ResponseEnvelope[list[schemas.part.PartUsageHistoryOut]])
async def list_part_usage_history(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=1000),
    search: str | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    sort: str | None = Query(None, description="정렬 필드"),
    order: Literal["asc", "desc"] = Query("asc"),
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    전체 파트 출고 이력 조회 (납품이력의 파트 버전).
    파트 모델명·파트넘버·고객사명을 함께 조회해, 어떤 파트가 어디로 나갔는지 한 줄로 읽히게 한다.
    관리자 승인이 완료된 출고 건만 기록되어 있다.
    """
    skip = (page - 1) * limit

    base_filters = []
    if search:
        base_filters.append(
            models.PartInventory.model.ilike(f"%{search}%")
            | models.PartInventory.part_number.ilike(f"%{search}%")
            | models.PartUsage.po_number.ilike(f"%{search}%")
            | models.Customer.name.ilike(f"%{search}%")
        )
    if date_from:
        base_filters.append(models.PartUsage.used_date >= date_from)
    if date_to:
        base_filters.append(models.PartUsage.used_date <= date_to)

    query = (
        select(models.PartUsage, models.PartInventory, models.Customer.name)
        .join(models.PartInventory, models.PartInventory.id == models.PartUsage.part_id)
        # 고객사가 지워진 과거 이력도 목록에서 빠지지 않도록 outer join
        .outerjoin(models.Customer, models.Customer.id == models.PartUsage.customer_id)
    )
    count_query = (
        select(func.count(models.PartUsage.id))
        .join(models.PartInventory, models.PartInventory.id == models.PartUsage.part_id)
        .outerjoin(models.Customer, models.Customer.id == models.PartUsage.customer_id)
    )
    for f in base_filters:
        query = query.where(f)
        count_query = count_query.where(f)

    U, P = models.PartUsage, models.PartInventory
    fields = {"used_date": U.used_date, "part": P.model, "category": P.category, "qty": U.qty,
              "customer": models.Customer.name, "po_number": U.po_number, "location": U.location,
              "reason": U.reason}
    query = query.order_by(*order_by_clause(
        sort, order, fields, default=[U.used_date.desc(), U.created_at.desc()],
        tiebreak=[U.used_date.desc(), U.id.desc()],
    )).offset(skip).limit(limit)

    result = await db.execute(query)
    rows = [
        schemas.part.PartUsageHistoryOut(
            id=usage.id,
            part_id=usage.part_id,
            part_model=part.model,
            part_number=part.part_number,
            category=part.category,
            used_date=usage.used_date,
            qty=usage.qty,
            customer_id=usage.customer_id,
            customer_name=customer_name,
            po_number=usage.po_number,
            location=usage.location,
            reason=usage.reason,
            created_at=usage.created_at,
        )
        for usage, part, customer_name in result.all()
    ]

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    total_pages = (total + limit - 1) // limit

    return ResponseEnvelope(
        data=rows,
        meta=MetaSchema(total=total, page=page, limit=limit, total_pages=total_pages),
    )


@router.get("/{id}", response_model=ResponseEnvelope[schemas.part.PartInventoryOut])
async def get_part(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """특정 파트 단건 조회"""
    part = await crud.part_inventory.get(db, id=id)
    if not part:
        raise HTTPException(status_code=404, detail="해당 파트 재고를 찾을 수 없습니다.")
    return ResponseEnvelope(data=part)


@router.patch("/{id}", response_model=ResponseEnvelope[schemas.part.PartInventoryOut])
async def update_part(
    id: int,
    obj_in: schemas.part.PartInventoryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """파트 정보 수정 (PATCH를 사용한 부분 수정). 수량(qty)은 결재 승인 전용 경로로만 변경됩니다."""
    part = await crud.part_inventory.get(db, id=id)
    if not part:
        raise HTTPException(status_code=404, detail="해당 파트 재고를 찾을 수 없습니다.")

    if obj_in.project_id is not None:
        project = await crud.project.get(db, id=obj_in.project_id)
        if not project:
            raise HTTPException(status_code=400, detail="유효하지 않은 프로젝트 ID입니다.")

    before_state = {"model": part.model, "qty": part.qty, "status": part.status, "location": part.location,
                    **snapshot(part, obj_in)}
    # 수량은 관리자 승인 절차(PATCH /{id}/qty)를 통해서만 변경 가능
    update_data = obj_in.model_dump(exclude_unset=True, exclude={"qty"})
    updated = await crud.part_inventory.update(db, db_obj=part, obj_in=update_data)
    await log_action(
        db,
        user_id=current_user.id,
        action="UPDATE",
        resource_type="PART",
        resource_id=id,
        before=before_state,
        after=obj_in.model_dump(exclude_unset=True, exclude={"qty"}, mode="json"),
    )
    return ResponseEnvelope(data=updated)


@router.delete("/{id}", response_model=ResponseEnvelope[schemas.part.PartInventoryOut])
async def delete_part(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """파트 재고 삭제 (Soft Delete)"""
    part = await crud.part_inventory.get(db, id=id)
    if not part:
        raise HTTPException(status_code=404, detail="해당 파트 재고를 찾을 수 없습니다.")

    deleted = await crud.part_inventory.remove(db, id=id)
    await log_action(
        db,
        user_id=current_user.id,
        action="DELETE",
        resource_type="PART",
        resource_id=id,
        before={"model": part.model, "qty": part.qty},
    )
    return ResponseEnvelope(data=deleted)


@router.get("/{id}/usage", response_model=ResponseEnvelope[list[schemas.part.PartUsageOut]])
async def list_part_usage(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """파트 출고/사용 이력 조회 (관리자 승인이 완료된 건만 기록됩니다)"""
    part = await crud.part_inventory.get(db, id=id)
    if not part:
        raise HTTPException(status_code=404, detail="해당 파트를 찾을 수 없습니다.")

    result = await db.execute(
        select(models.PartUsage)
        .where(models.PartUsage.part_id == id)
        .order_by(models.PartUsage.used_date.desc(), models.PartUsage.created_at.desc())
    )
    return ResponseEnvelope(data=result.scalars().all())


@router.post("/{id}/usage", response_model=ResponseEnvelope[schemas.part.ApprovalOut], status_code=status.HTTP_202_ACCEPTED)
async def create_part_usage(
    id: int,
    obj_in: schemas.part.PartUsageCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    파트 사용(출고) 결재 요청 등록
    - 직접 반영되지 않고, 결재 테이블(approvals)에 PENDING 상태로 예약됩니다.
    - ADMIN이 승인해야 실제 재고 차감 및 사용 이력 기록이 이루어집니다.
    """
    part = await crud.part_inventory.get(db, id=id)
    if not part:
        raise HTTPException(status_code=404, detail="해당 파트를 찾을 수 없습니다.")

    if part.qty < obj_in.qty:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"출고 수량이 재고 수량보다 많습니다. (현재 재고: {part.qty})"
        )

    # 고객사 검증
    cust = await crud.customer.get(db, id=obj_in.customer_id)
    if not cust:
        raise HTTPException(status_code=400, detail="유효하지 않은 고객사 ID입니다.")

    approval_req = models.Approval(
        requester_id=current_user.id,
        resource_type="PART_USAGE",
        resource_id=id,
        status="PENDING",
        reason=obj_in.reason,
        payload={
            "customer_id": obj_in.customer_id,
            "used_date": (obj_in.used_date or date.today()).isoformat(),
            "location": obj_in.location,
            "reason": obj_in.reason,
            "qty": obj_in.qty,
            # 비교·연결은 정규화한 키로 한다 (po403813 / PO 403813 → PO403813)
            "po_number": normalize_po(obj_in.po_number),
        }
    )
    db.add(approval_req)
    await db.commit()
    await db.refresh(approval_req)

    # 관리자에게 Discord 알림 (응답 후 전송 — 실패해도 요청에는 영향 없음)
    background_tasks.add_task(
        notify_approval_requested,
        approval_id=approval_req.id,
        resource_type="PART_USAGE",
        part_label=(f"{part.model} ({part.part_number})" if part.part_number else part.model),
        current_qty=part.qty,
        payload=dict(approval_req.payload or {}),
        reason=obj_in.reason,
        requester_name=current_user.name or current_user.email,
        customer_name=cust.name,
    )

    return ResponseEnvelope(data=approval_req)


@router.patch("/{id}/qty", response_model=ResponseEnvelope[schemas.part.ApprovalOut], status_code=status.HTTP_202_ACCEPTED)
async def request_part_qty_update(
    id: int,
    background_tasks: BackgroundTasks,
    target_qty: int = Query(..., ge=0),
    reason: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    [핵심 비즈니스 로직 §4] 파트 수량 강제 수정
    - 직접 수정되지 않고, 결재 테이블(approvals)에 PENDING 상태로 결재 요청이 예약됩니다.
    - ADMIN이 승인해 주어야만 최종 반영이 완료됩니다.
    """
    part = await crud.part_inventory.get(db, id=id)
    if not part:
        raise HTTPException(status_code=404, detail="해당 파트를 찾을 수 없습니다.")
        
    # 결재 승인 대기 레코드 생성
    approval_req = models.Approval(
        requester_id=current_user.id,
        resource_type="PART_QTY",
        resource_id=id,
        status="PENDING",
        reason=reason,
        payload={"qty": target_qty}
    )
    db.add(approval_req)
    await db.commit()
    await db.refresh(approval_req)

    # 관리자에게 Discord 알림 (응답 후 전송 — 실패해도 요청에는 영향 없음)
    background_tasks.add_task(
        notify_approval_requested,
        approval_id=approval_req.id,
        resource_type="PART_QTY",
        part_label=(f"{part.model} ({part.part_number})" if part.part_number else part.model),
        current_qty=part.qty,
        payload={"qty": target_qty},
        reason=reason,
        requester_name=current_user.name or current_user.email,
    )

    return ResponseEnvelope(data=approval_req)
