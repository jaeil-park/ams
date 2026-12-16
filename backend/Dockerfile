FROM python:3.12-slim

# ─── 릴리즈 버전 (CI에서 --build-arg APP_VERSION=x.y.z 로 주입) ─────────────────
ARG APP_VERSION=0.0.0
ENV APP_VERSION=${APP_VERSION}

# ─── 시스템 의존성 ─────────────────────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ─── Python 패키지 설치 (레이어 캐시 최적화) ────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ─── 소스코드 복사 ────────────────────────────────────────────────────────────
COPY . .

EXPOSE 8000

# ─── 헬스체크 ─────────────────────────────────────────────────────────────────
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# ─── 실행 ─────────────────────────────────────────────────────────────────────
# workers 수 = (CPU 코어 수 × 2) + 1 권장, 단일 NAS에서는 2로 고정
# 기동 전에 DB 마이그레이션을 먼저 적용한다 (이미 최신이면 아무것도 하지 않음)
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2"]
