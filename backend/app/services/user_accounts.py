"""
app/services/user_accounts.py — 사용자 삭제

프로젝트·승인·첨부·감사 로그가 사용자 행을 참조하므로 행은 남기고 계정만 없앤다.
이름은 이력 표시용으로 남기고, 로그인 정보는 지우고, 목록과 로그인에서 제외한다.
"""

import secrets
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.models.user import User


def retire_user(user: User) -> None:
    user.email = f"deleted-{user.id}"          # 같은 계정으로 다시 등록할 수 있게 비운다
    user.password_hash = get_password_hash(secrets.token_urlsafe(32))
    user.role = "USER"
    user.is_active = False
    user.deleted_at = datetime.now(timezone.utc)


async def has_other_emergency_admin(db: AsyncSession, excluded_ids: set[int]) -> bool:
    """제외할 계정을 빼고도 NAS 없이 로그인할 수 있는 관리자가 남는지"""
    count = (await db.execute(select(func.count(User.id)).where(
        User.auth_source == "LOCAL", User.role == "ADMIN", User.is_active.is_(True),
        User.deleted_at.is_(None), User.id.not_in(excluded_ids),
    ))).scalar() or 0
    return count > 0
