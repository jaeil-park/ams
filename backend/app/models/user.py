"""
app/models/user.py — User DB 모델
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    """사용자 테이블"""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="USER", nullable=False)  # ADMIN, USER
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # LOCAL: email 이 이메일 주소, 비밀번호는 AMS 가 확인 / NAS: email 이 NAS 아이디(@ 없음), 비밀번호는 NAS 가 확인
    auth_source: Mapped[str] = mapped_column(String(20), default="LOCAL", server_default="LOCAL", nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
