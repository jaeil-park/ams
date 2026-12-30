"""
app/services/nas_auth.py — Synology DSM 계정 확인 (DSM 7 Web API: SYNO.API.Auth)

비밀번호는 저장하지도 로그에 남기지도 않는다. 확인이 끝난 DSM 세션은 바로 닫는다.
비밀번호 규칙·만료·비활성화·2단계 인증은 DSM 이 판단한 결과를 그대로 따른다.
"""

import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# DSM 오류 코드 → (HTTP 상태, 안내 문구, 사유, 실패 횟수에 포함)
_BAD = (401, "아이디 또는 비밀번호가 올바르지 않습니다.", "BAD_CREDENTIALS", True)
_EXPIRED = (403, "NAS 비밀번호가 만료되었습니다. NAS(DSM)에 로그인해 비밀번호를 변경한 뒤 다시 시도하세요.", "PASSWORD_EXPIRED", False)
_ERRORS = {
    400: _BAD,
    401: (403, "NAS에서 비활성화된 계정입니다.", "NAS_DISABLED", True),
    402: (403, "이 NAS 계정에는 로그인 권한이 없습니다. NAS 관리자에게 DSM 또는 File Station 권한을 요청하세요.", "NAS_DENIED", False),
    403: (400, "2단계 인증번호를 입력하세요.", "OTP_REQUIRED", False),
    404: (400, "2단계 인증번호가 올바르지 않습니다.", "OTP_REQUIRED", True),
    406: (403, "NAS 정책상 2단계 인증 설정이 필요합니다. NAS(DSM)에서 먼저 설정하세요.", "OTP_SETUP", False),
    407: (503, "NAS가 AMS 서버의 접속을 차단했습니다. NAS 관리자가 자동 차단 목록에서 AMS 주소를 해제해야 합니다.", "NAS_BLOCKED", False),
    408: _EXPIRED,
    409: _EXPIRED,
    410: _EXPIRED,
}


# DSM 은 일반 계정에 모르는 앱 이름(session)을 주면 402 로 거절하므로 실제 앱 이름을 쓴다.
# DSM 화면 권한이 없는 직원도 File Station 권한이 있으면 로그인할 수 있게 차례로 확인한다.
_SESSIONS = ("webui", "FileStation")
_TIMEOUT_SEC = 30.0   # 비밀번호가 틀리면 DSM 이 일부러 늦게(5초 이상) 답한다


class NasAuthError(Exception):
    def __init__(self, status_code: int, detail: str, reason: str, counts: bool):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.reason = reason
        self.counts = counts


def nas_login_enabled() -> bool:
    return bool(settings.NAS_AUTH_URL.strip())


def _unavailable() -> NasAuthError:
    return NasAuthError(503, "NAS에 연결할 수 없어 로그인을 확인하지 못했습니다. 잠시 후 다시 시도하세요.",
                        "NAS_UNAVAILABLE", False)


async def verify_nas_login(account: str, password: str, otp_code: str = "",
                           transport: httpx.AsyncBaseTransport | None = None) -> None:
    """계정이 맞으면 그냥 돌아오고, 아니면 NasAuthError 를 낸다."""
    url = settings.NAS_AUTH_URL.strip().rstrip("/") + "/webapi/entry.cgi"
    data = {
        "api": "SYNO.API.Auth", "version": "6", "method": "login",
        "account": account, "passwd": password, "format": "sid",
    }
    if otp_code:
        data["otp_code"] = otp_code
    async with httpx.AsyncClient(timeout=_TIMEOUT_SEC, verify=settings.NAS_AUTH_VERIFY_TLS, transport=transport) as client:
        for session in _SESSIONS:
            try:
                # 주소창·접속 기록에 비밀번호가 남지 않도록 POST 본문으로 보낸다
                res = await client.post(url, data={**data, "session": session})
                res.raise_for_status()
                body = res.json()
                if not isinstance(body, dict):
                    raise ValueError("unexpected body")
            except (httpx.HTTPError, ValueError) as exc:
                logger.error("NAS 로그인 확인 실패: %s", type(exc).__name__)
                raise _unavailable() from None
            if (body.get("error") or {}).get("code") != 402:
                break

        if body.get("success") is not True:
            code = (body.get("error") or {}).get("code")
            if code not in _ERRORS:
                logger.error("NAS 로그인 확인: 알 수 없는 오류 코드 %s", code)
                raise _unavailable()
            raise NasAuthError(*_ERRORS[code])

        sid = (body.get("data") or {}).get("sid")
        if sid:
            try:
                await client.post(url, data={
                    "api": "SYNO.API.Auth", "version": "6", "method": "logout", "session": session, "_sid": sid,
                })
            except httpx.HTTPError:
                logger.warning("NAS 확인용 세션을 닫지 못했습니다")
