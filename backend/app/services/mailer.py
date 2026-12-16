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


def _tls_context(legacy: bool) -> ssl.SSLContext:
    """legacy=True 는 TLS 1.0/1.1 과 오래된 암호군을 허용한다 (구형 메일 서버용). 인증서 검증은 그대로 한다."""
    ctx = ssl.create_default_context()
    if legacy:
        ctx.minimum_version = ssl.TLSVersion.TLSv1
        ctx.set_ciphers("DEFAULT:@SECLEVEL=0")
        ctx.options |= getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0)
    return ctx


def _send_once(msg: EmailMessage, ctx: ssl.SSLContext) -> None:
    host, port = settings.SMTP_HOST, settings.SMTP_PORT
    security = (settings.SMTP_SECURITY or "starttls").lower()
    timeout = settings.SMTP_TIMEOUT_SEC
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


def _hint(exc: BaseException) -> str:
    security = (settings.SMTP_SECURITY or "starttls").lower()
    port = settings.SMTP_PORT
    if isinstance(exc, ssl.SSLError):
        if "WRONG_VERSION_NUMBER" in str(exc):
            return f"포트 {port}는 암호화 없이 시작하는 포트입니다. SMTP_SECURITY=starttls 로 바꿔 보세요"
        return (f"TLS 연결이 끊겼습니다 (현재 SMTP_SECURITY={security}, SMTP_PORT={port}). "
                "465 포트는 ssl, 587 포트는 starttls 가 맞는지 확인하세요")
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        return "계정 또는 비밀번호가 거부되었습니다. 메일 호스팅에서 외부 SMTP 사용이 허용되어 있는지도 확인하세요"
    if isinstance(exc, (TimeoutError, OSError)) and not isinstance(exc, smtplib.SMTPException):
        return f"메일 서버 {settings.SMTP_HOST}:{port} 에 연결하지 못했습니다. 포트와 방화벽을 확인하세요"
    return ""


def _send_sync(msg: EmailMessage) -> None:
    try:
        _send_once(msg, _tls_context(legacy=False))
        return
    except ssl.SSLError as exc:
        if "WRONG_VERSION_NUMBER" in str(exc):
            raise RuntimeError(f"{exc} ({_hint(exc)})") from exc
        logger.warning("SMTP TLS 협상 실패, 구형 TLS 허용으로 재시도: %s", exc)
        first = exc
    except Exception as exc:  # noqa: BLE001
        hint = _hint(exc)
        if hint:
            raise RuntimeError(f"{exc} ({hint})") from exc
        raise
    try:
        _send_once(msg, _tls_context(legacy=True))
        logger.warning("SMTP 서버가 구형 TLS 만 지원합니다. 구형 TLS 로 발송했습니다")
    except Exception as exc:  # noqa: BLE001
        hint = _hint(exc) or _hint(first)
        raise RuntimeError(f"{exc} ({hint})" if hint else str(exc)) from exc


async def send_mail(*, to: list[str], subject: str, body: str, attachments: list[Attachment] | None = None) -> None:
    """메일 1통 발송. 실패하면 예외를 그대로 올린다 (호출하는 쪽에서 기록·재시도)."""
    if not is_configured():
        raise RuntimeError("SMTP 설정이 없습니다 (SMTP_HOST, SMTP_FROM/SMTP_USER)")
    if not to:
        raise ValueError("받는 사람이 없습니다")
    msg = build_message(to=to, subject=subject, body=body, attachments=attachments or [])
    await asyncio.to_thread(_send_sync, msg)
    logger.info("메일 발송 완료: %s → %s", subject, ", ".join(to))
