"""
app/models/report_dispatch.py — 정기 보고 메일 발송 기록

- (kind, period_key) 가 유일하다. 같은 분기 보고서가 두 번 나가지 않게 하는 잠금 역할을 겸한다.
  (backend 는 uvicorn worker 2개로 돌기 때문에 스케줄러도 2개가 돈다 → 먼저 행을 만든 쪽만 발송)
- 정기 발송: period_key = '2026Q4' / 수동 발송: period_key = 'MANUAL-20261216T101500'
"""

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class ReportDispatch(Base, TimestampMixin):
    __tablename__ = "report_dispatches"
    __table_args__ = (UniqueConstraint("kind", "period_key", name="uq_report_dispatches_kind_period"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    kind: Mapped[str] = mapped_column(String(50), nullable=False)          # PART_STOCK
    period_key: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)        # SENDING / SENT / FAILED
    recipients: Mapped[str] = mapped_column(String(500), nullable=False)
    item_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
