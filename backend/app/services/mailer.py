"""
app/services/mailer.py — 회사 메일 서버(SMTP) 메일 발송

- 표준 라이브러리 smtplib 를 스레드에서 돌린다 (이벤트 루프를 막지 않기 위해).
- SMTP_SECURITY: starttls(587) / ssl(465) / none(사내 릴레이 25)
- 계정·비밀번호는 로그에 남기지 않는다.
"""

from __future__ import annotations

import asyncio
import logging
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from app.core.config import settings

logger = logging.getLogger(__name__)

XLSX_MIME = ("application", "vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@dataclass
class Attachment:
    filename: str
    content: bytes
    maintype: str = XLSX_MIME[0]
    subtype: str = XLSX_MIME[1]


def is_configured() -> bool:
    return bool(settings.SMTP_HOST and (settings.SMTP_FROM or settings.SMTP_USER))


def parse_recipients(value: str) -> list[str]:
    return [x.strip() for x in (value or "").replace(";", ",").split(",") if x.strip()]


def build_message(*, to: list[str], subject: str, body: str, attachments: list[Attachment]) -> EmailMessage:
    sender = settings.SMTP_FROM or settings.SMTP_USER
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = ", ".join(to)
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=sender.split("@")[-1] if "@" in sender else None)
    msg.set_content(body)
    for a in attachments:
        msg.add_attachment(a.content, maintype=a.maintype, subtype=a.subtype, filename=a.filename)
    return msg


def _send_sync(msg: EmailMessage) -> None:
    host, port = settings.SMTP_HOST, settings.SMTP_PORT
    security = (settings.SMTP_SECURITY or "starttls").lower()
    timeout = settings.SMTP_TIMEOUT_SEC
    ctx = ssl.create_default_context()
    if security == "ssl":
        server: smtplib.SMTP = smtplib.SMTP_SSL(host, port, timeout=timeout, context=ctx)
    else:
        server = smtplib.SMTP(host, port, timeout=timeout)
    try:
        server.ehlo()
        if security == "starttls":
            server.starttls(context=ctx)
            server.ehlo()
        if settings.SMTP_USER and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)
    finally:
        try:
            server.quit()
        except Exception:  # noqa: BLE001 — 이미 끊긴 연결
            pass


async def send_mail(*, to: list[str], subject: str, body: str, attachments: list[Attachment] | None = None) -> None:
    """메일 1통 발송. 실패하면 예외를 그대로 올린다 (호출하는 쪽에서 기록·재시도)."""
    if not is_configured():
        raise RuntimeError("SMTP 설정이 없습니다 (SMTP_HOST, SMTP_FROM/SMTP_USER)")
    if not to:
        raise ValueError("받는 사람이 없습니다")
    msg = build_message(to=to, subject=subject, body=body, attachments=attachments or [])
    await asyncio.to_thread(_send_sync, msg)
    logger.info("메일 발송 완료: %s → %s", subject, ", ".join(to))
