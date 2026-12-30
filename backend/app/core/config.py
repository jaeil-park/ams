"""
app/core/config.py — 환경변수 관리 (pydantic-settings)
하드코딩 환경변수 금지 → Settings 참조 (claude_rule.md §4)
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """애플리케이션 설정 — .env 파일 또는 환경변수에서 로드"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ─── Application ─────────────────────────────
    APP_NAME: str = "AMS"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # ─── Database ────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://ams:ams_dev_password@localhost:5432/ams_db"

    # ─── JWT Auth ────────────────────────────────
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440   # 24h
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ─── NAS(Synology DSM) 로그인 ────────────────
    # 비우면 NAS 로그인 꺼짐. AMS 가 도는 NAS 의 DSM 주소 (예: http://192.168.0.22:5000)
    NAS_AUTH_URL: str = ""
    # https + IP 주소면 인증서 이름이 맞지 않는다. 같은 NAS 안에서 접속할 때만 false 로 둔다
    NAS_AUTH_VERIFY_TLS: bool = True

    # ─── CORS ────────────────────────────────────
    FRONTEND_URL: str = "http://localhost:5173"

    # 알림 메시지에 넣을 AMS 접속 주소 (예: http://ezenuri.synology.me:8070). 비우면 FRONTEND_URL 사용
    APP_PUBLIC_URL: str = ""

    # ─── Discord 알림 ────────────────────────────
    # 둘 중 설정된 쪽으로 보낸다 (둘 다 설정하면 둘 다 보낸다). 비우면 알림 꺼짐.
    # - 웹후크: 채널에만 보낼 수 있다. URL 자체가 비밀번호이므로 저장소에 절대 커밋하지 않는다.
    # - 봇: DM 채널에도 보낼 수 있다. 봇이 그 채널(DM 상대)에 접근할 수 있어야 한다.
    DISCORD_WEBHOOK_URL: str = ""
    DISCORD_BOT_TOKEN: str = ""
    DISCORD_CHANNEL_ID: str = ""

    # ─── Dell TechDirect API ─────────────────────
    # 키가 없으면 Dell 조회는 WAITING_EXTENSION 으로 대기하고 브라우저 확장 프로그램이 처리한다
    DELL_API_CLIENT_ID: str = ""
    DELL_API_CLIENT_SECRET: str = ""
    DELL_API_TOKEN_URL: str = "https://apigtwb2c.us.dell.com/auth/oauth/v2/token"
    DELL_API_WARRANTY_URL: str = "https://apigtwb2c.us.dell.com/PROD/sbil/eapi/v5/asset-entitlements"
    # 출고 당시 구성품 목록 (서버 상세의 'Dell 출고 구성'). 키에 권한이 없으면 화면에 안내만 한다.
    DELL_API_COMPONENTS_URL: str = "https://apigtwb2c.us.dell.com/PROD/sbil/eapi/v5/asset-components"

    # ─── 메일 발송 (회사 메일 서버 SMTP) ─────────
    # SMTP_HOST 가 비어 있으면 메일 기능 전체가 꺼진다. 계정·비밀번호는 Portainer 환경변수로만 넣는다 (.env 커밋 금지)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_SECURITY: str = "starttls"   # starttls(587) / ssl(465) / none(25, 사내 릴레이)
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""               # 비우면 SMTP_USER 사용
    SMTP_TIMEOUT_SEC: float = 30.0

    # ─── 분기 파트 재고 보고 메일 ────────────────
    # 3·6·9·12월 마지막 금요일, PART_REPORT_HOUR 시 이후 한 번 발송 (Asia/Seoul)
    PART_REPORT_ENABLED: bool = True
    PART_REPORT_TO: str = "support@ezenuri.com"   # 여러 명이면 쉼표로 구분
    PART_REPORT_HOUR: int = 9
    PART_REPORT_CHECK_SEC: float = 600.0          # 발송 시점 확인 주기
    PART_REPORT_MAX_ATTEMPTS: int = 3             # 발송 실패 시 같은 날 재시도 횟수

    # ─── 워런티 조회 ──────────────────────────────
    WARRANTY_LOOKUP_MAX: int = 200          # 한 번에 요청할 수 있는 최대 시리얼 수
    WARRANTY_WORKER_STALE_SEC: int = 180    # 작업자 응답이 이 시간 이상 없으면 '중지'로 표시

    # ─── 사내 시스템 연동 (읽기 전용 /api/v1/integrations) ───
    # 이력 검색 서버와 같은 값을 넣는다. 32자 이상, 비우면 연동 API 꺼짐 (.env 커밋 금지)
    INTEGRATION_TOKEN: str = ""

    # ─── HPE 자동 조회 (warranty-worker 컨테이너 전용) ───
    # 조회 전용 HPE 계정. 서버 환경변수로만 넣는다 (.env 커밋 금지)
    HPE_USERNAME: str = ""
    HPE_PASSWORD: str = ""
    HPE_STATE_PATH: str = "/data/hpe_state.json"   # 로그인 세션 보관 (볼륨 마운트)
    HPE_HEADLESS: bool = True
    HPE_LOOKUP_DELAY_SEC: float = 4.0              # 조회 사이 간격 (HPE 포털 부하 배려)
    HPE_POLL_SEC: float = 10.0                     # 대기열 확인 주기
    HPE_LOGIN_RETRY_SEC: float = 600.0             # 로그인 실패 후 재시도 간격


settings = Settings()
