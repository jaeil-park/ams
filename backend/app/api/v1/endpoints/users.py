from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, require_admin
from app.crud import crud_user
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate, UserOut
from app.schemas.common import ResponseEnvelope
from app.services.audit import log_action
from app.services.user_accounts import has_other_emergency_admin, retire_user

router = APIRouter()


class CleanupRequest(BaseModel):
    user_ids: List[int] = Field(..., min_length=1)


async def _get_user(db: AsyncSession, id: int) -> User:
    user = await crud_user.user.get(db=db, id=id)
    if not user or user.deleted_at is not None:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    return user


async def _keep_emergency_admin(db: AsyncSession, users: list[User]) -> None:
    """NAS 장애 때 쓸 AMS 자체 관리자 계정이 하나는 남게 한다."""
    losing = {u.id for u in users if u.auth_source == "LOCAL" and u.role == "ADMIN" and u.is_active}
    if losing and not await has_other_emergency_admin(db, losing):
        raise HTTPException(status_code=400, detail="NAS 장애에 대비해 이메일로 로그인하는 관리자 계정을 하나 이상 남겨야 합니다.")


async def _retire(db: AsyncSession, users: list[User], actor: User) -> None:
    for u in users:
        before = {"account": u.email, "name": u.name, "role": u.role}
        retire_user(u)
        await log_action(db, user_id=actor.id, action="DELETE", resource_type="USER", resource_id=u.id, before=before)

@router.get("", response_model=ResponseEnvelope[List[UserOut]])
async def read_users(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_admin),
) -> Any:
    """사용자 목록을 조회합니다 (ADMIN 전용)."""
    from sqlalchemy import func
    
    query = select(User).where(User.deleted_at.is_(None)).order_by(User.id).offset(skip).limit(limit)
    result = await db.execute(query)
    users = result.scalars().all()
    
    count_query = select(func.count(User.id)).where(User.deleted_at.is_(None))
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    users_out = [UserOut.model_validate(u) for u in users]
    
    total_pages = (total + limit - 1) // limit if limit > 0 else 1
    page = (skip // limit) + 1 if limit > 0 else 1
    
    return ResponseEnvelope(
        data=users_out,
        meta={"total": total, "page": page, "limit": limit, "total_pages": total_pages}
    )

@router.post("", response_model=ResponseEnvelope[UserOut])
async def create_user(
    *,
    db: AsyncSession = Depends(get_db),
    user_in: UserCreate,
    current_user: User = Depends(require_admin),
) -> Any:
    """새 사용자를 생성합니다 (ADMIN 전용)."""
    if "@" not in user_in.email:
        raise HTTPException(status_code=400, detail="이메일 주소로만 만들 수 있습니다. NAS 계정은 처음 로그인할 때 자동으로 등록됩니다.")
    user = await crud_user.user.create(db=db, obj_in=user_in)
    return ResponseEnvelope(data=UserOut.model_validate(user))

@router.post("/cleanup", response_model=ResponseEnvelope[dict])
async def cleanup_local_users(
    *,
    db: AsyncSession = Depends(get_db),
    body: CleanupRequest,
    current_user: User = Depends(require_admin),
) -> Any:
    """수동으로 만든 계정을 한 번에 삭제합니다. NAS 로그인이 되는 관리자만 실행할 수 있습니다."""
    if current_user.auth_source != "NAS":
        raise HTTPException(status_code=400, detail="NAS 계정으로 로그인한 관리자만 실행할 수 있습니다.")
    ids = set(body.user_ids)
    users = list((await db.execute(select(User).where(
        User.id.in_(ids), User.auth_source == "LOCAL", User.deleted_at.is_(None)))).scalars().all())
    if len(users) != len(ids):
        raise HTTPException(status_code=400, detail="목록이 바뀌었습니다. 새로고침한 뒤 다시 시도하세요.")
    if not await has_other_emergency_admin(db, ids):
        raise HTTPException(status_code=400, detail="NAS 장애에 대비해 이메일로 로그인하는 관리자 계정을 하나 이상 남겨야 합니다.")
    await _retire(db, users, current_user)
    return ResponseEnvelope(data={"deleted": len(users)})

@router.get("/{id}", response_model=ResponseEnvelope[UserOut])
async def read_user(
    *,
    db: AsyncSession = Depends(get_db),
    id: int,
    current_user: User = Depends(require_admin),
) -> Any:
    """특정 사용자를 조회합니다 (ADMIN 전용)."""
    user = await _get_user(db, id)
    return ResponseEnvelope(data=UserOut.model_validate(user))

@router.patch("/{id}", response_model=ResponseEnvelope[UserOut])
async def update_user(
    *,
    db: AsyncSession = Depends(get_db),
    id: int,
    user_in: UserUpdate,
    current_user: User = Depends(require_admin),
) -> Any:
    """사용자 정보를 수정합니다 (ADMIN 전용)."""
    user = await _get_user(db, id)

    # 자기 자신은 비활성화하거나 관리자 권한을 해제할 수 없음
    if user.id == current_user.id:
        if getattr(user_in, "is_active", None) is False:
            raise HTTPException(status_code=400, detail="자기 자신의 계정은 비활성화할 수 없습니다.")
        if getattr(user_in, "role", None) is not None and user_in.role != user.role:
            raise HTTPException(status_code=400, detail="자기 자신의 권한은 변경할 수 없습니다.")

    if user.auth_source == "NAS" and user_in.password:
        raise HTTPException(status_code=400, detail="NAS 계정의 비밀번호는 NAS에서 변경하세요.")
    if user_in.is_active is False or (user_in.role is not None and user_in.role != "ADMIN"):
        await _keep_emergency_admin(db, [user])

    user = await crud_user.user.update(db=db, db_obj=user, obj_in=user_in)
    return ResponseEnvelope(data=UserOut.model_validate(user))

@router.delete("/{id}", response_model=ResponseEnvelope[UserOut])
async def delete_user(
    *,
    db: AsyncSession = Depends(get_db),
    id: int,
    current_user: User = Depends(require_admin),
) -> Any:
    """사용자를 삭제합니다. 이력에 남은 이름은 유지됩니다 (ADMIN 전용)."""
    user = await _get_user(db, id)
    
    # 자기 자신은 삭제 할 수 없음
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="자기 자신의 계정은 삭제할 수 없습니다.")
        
    await _keep_emergency_admin(db, [user])
    out = UserOut.model_validate(user)
    await _retire(db, [user], current_user)
    return ResponseEnvelope(data=out)
