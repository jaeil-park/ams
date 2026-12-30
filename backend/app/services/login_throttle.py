"""app/services/login_throttle.py — 계정별 로그인 실패 제한 (5회 실패 → 마지막 실패 후 15분 잠금)"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.login_throttle import LoginThrottle

MAX_FAILURES = 5
LOCK = timedelta(minutes=15)


def _cutoff() -> datetime:
    return datetime.now(timezone.utc) - LOCK


async def is_locked(db: AsyncSession, account: str) -> bool:
    row = await db.get(LoginThrottle, account, populate_existing=True)
    if not row or row.failures < MAX_FAILURES:
        return False
    last = row.last_failed_at
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    return last > _cutoff()


async def record_failure(db: AsyncSession, account: str) -> None:
    """이 뒤에 HTTPException 을 내면 요청 세션이 롤백되므로 여기서 바로 커밋한다."""
    now = datetime.now(timezone.utc)
    await db.execute(delete(LoginThrottle).where(LoginThrottle.last_failed_at <= _cutoff())
                     .execution_options(synchronize_session=False))
    bump = (update(LoginThrottle).where(LoginThrottle.account == account)
            .values(failures=LoginThrottle.failures + 1, last_failed_at=now)
            .execution_options(synchronize_session=False))
    if (await db.execute(bump)).rowcount == 0:
        try:
            async with db.begin_nested():
                await db.execute(LoginThrottle.__table__.insert().values(
                    account=account, failures=1, last_failed_at=now))
        except IntegrityError:   # 동시에 들어온 첫 실패
            await db.execute(bump)
    await db.commit()


async def clear(db: AsyncSession, account: str) -> None:
    await db.execute(delete(LoginThrottle).where(LoginThrottle.account == account)
                     .execution_options(synchronize_session=False))
