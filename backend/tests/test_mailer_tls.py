import ssl
import pytest
from app.services import mailer


def test_legacy_context_builds():
    ctx = mailer._tls_context(legacy=True)
    assert ctx.minimum_version == ssl.TLSVersion.TLSv1
    assert ctx.verify_mode == ssl.CERT_REQUIRED


def test_retries_with_legacy_tls_on_handshake_eof(monkeypatch):
    calls = []

    def fake(msg, ctx):
        calls.append(ctx.minimum_version)
        if len(calls) == 1:
            raise ssl.SSLError(8, "[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol")

    monkeypatch.setattr(mailer, "_send_once", fake)
    mailer._send_sync(object())
    assert calls[1] == ssl.TLSVersion.TLSv1 and len(calls) == 2


def test_wrong_version_gives_hint_without_retry(monkeypatch):
    calls = []

    def fake(msg, ctx):
        calls.append(1)
        raise ssl.SSLError(1, "[SSL: WRONG_VERSION_NUMBER] wrong version number")

    monkeypatch.setattr(mailer, "_send_once", fake)
    with pytest.raises(RuntimeError, match="starttls"):
        mailer._send_sync(object())
    assert len(calls) == 1


def test_both_attempts_fail_reports_hint(monkeypatch):
    def fake(msg, ctx):
        raise ssl.SSLError(8, "[SSL: UNEXPECTED_EOF_WHILE_READING] EOF")

    monkeypatch.setattr(mailer, "_send_once", fake)
    with pytest.raises(RuntimeError, match="SMTP_SECURITY"):
        mailer._send_sync(object())
