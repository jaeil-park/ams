# AMS — TODO & 진행 이력

> **업데이트 규칙**: 작업 완료 시 `[ ]` → `[x]`로 변경하고, 하단에 완료일시 기록  
> **작업 중**: `[ ]` 앞에 `🔧` 추가  
> **블로킹**: `[ ]` 앞에 `🚫` 추가 (이유 옆에 기재)

---

## 📊 전체 진행률

| Phase | 내용 | 진행률 |
|---|---|---|
| Phase 0 | 환경 세팅 | ✅ 100% |
| Phase 1 | 백엔드 코어 | ✅ 100% |
| Phase 2 | 프론트엔드 코어 | ✅ 100% |
| Phase 3 | 도메인 기능 구현 | ✅ 100% |
| Phase 4 | 통합 연동 | ✅ 100% |
| Phase 5 | Docker & 배포 | 🔧 80% |

---

## Phase 0 — 프로젝트 환경 세팅

### 0-1. 모노레포 구조 초기화
- [x] `ams/` 루트 디렉토리 생성
- [x] `frontend/`, `backend/`, `infra/` 하위 디렉토리 생성
- [x] 루트 `.gitignore` 작성 (`.env`, `node_modules`, `__pycache__`, `*.pyc`)
- [x] `README.md` 초안 작성
- [x] Git 초기화 + 첫 커밋

### 0-2. Frontend 환경
- [x] `npm create vue@latest frontend` (Vue3 + TypeScript + Router + Pinia 선택)
- [x] Tailwind CSS v3 설치 및 설정
- [x] `tailwind.config.ts` — AMS 커스텀 색상 토큰 등록
- [x] `src/assets/styles/main.css` — Tailwind directives + 글로벌 스타일
- [x] @lucide/vue 설치 (lucide-vue-next deprecated → @lucide/vue 교체)
- [x] Axios 설치 + `src/utils/api.ts` Axios 인스턴스 구성 (baseURL, 인터셉터)
- [x] VueUse 설치
- [x] 절대경로 alias 설정 (`@/` → `src/`)
- [x] Vite proxy 설정 (개발 환경 API 프록시)

### 0-3. Backend 환경
- [x] Python 가상환경 생성 (`python -m venv .venv`) — Python 3.14.3
- [x] `requirements.txt` 작성 및 패키지 설치
- [x] `FastAPI`, `SQLAlchemy 2.0`, `Alembic`, `asyncpg` 포함
- [x] `app/core/config.py` — pydantic-settings 기반 환경변수 관리
- [x] `app/db/session.py` — async_sessionmaker 설정
- [x] `app/db/base.py` — DeclarativeBase + 공통 컬럼 (created_at, updated_at)
- [x] `alembic.ini` + `alembic/env.py` async 설정
- [x] `main.py` — FastAPI 앱 초기화 + CORS 설정

### 0-4. 개발 DB 세팅
- [x] `docker-compose.yml` — PostgreSQL 15 + pgAdmin 서비스 정의
- [x] DB 컨테이너 실행 확인
- [x] Alembic 첫 마이그레이션 실행 (`alembic upgrade head`)
- [x] `.env.example` 작성

---

## Phase 1 — 백엔드 코어

### 1-1. 데이터베이스 모델 (models/)
- [x] `models/user.py` — User (id, email, password_hash, name, role, is_active) (✅ 2026-05-29)
- [x] `models/customer.py` — Customer (code, name, biz_no, manager, phone, status) (✅ 2026-05-29)
- [x] `models/address.py` — Address (customer_id, location, address, memo) (✅ 2026-05-29)
- [x] `models/project.py` — Project (po_number, name, customer_id, manager, phone, status, location, scheduled_date) (✅ 2026-05-29)
- [x] `models/server_inventory.py` — ServerInventory (serial_tag, category, model, vendor, status, project_id, in_date, host_name, service_ip, mgmt_ip, cpu_model, cpu_core, mem_capacity, mem_gen, mem_qty, disk1_spec, disk1_qty, disk1_raid, disk2_spec, disk2_qty, disk2_raid, nic1, nic2, bios_ver, idrac_ver, raid_ver, address_id, history) (✅ 2026-05-29)
- [x] `models/part_inventory.py` — PartInventory (category, model, qty, status, location, purchase_date, warranty_end, project_id) (✅ 2026-05-29)
- [x] `models/part_usage.py` — PartUsage (part_id, used_date, customer_id, location, reason, qty) (✅ 2026-05-29)
- [x] `models/warranty.py` — Warranty (server_id, start_date, end_date, source, last_synced) (✅ 2026-05-29)
- [x] `models/audit_log.py` — AuditLog (user_id, action, resource_type, resource_id, before, after) (✅ 2026-05-29)
- [x] `models/approval.py` — Approval (requester_id, approver_id, resource_type, resource_id, status, reason) (✅ 2026-05-29)
- [x] 전체 모델 `alembic revision --autogenerate -m "initial_schema"` + 검토 + `alembic upgrade head` (✅ 2026-05-29)

### 1-2. 인증 (Auth)
- [x] `app/core/security.py` — JWT 생성/검증 함수 (✅ 2026-05-29)
- [x] `app/core/deps.py` — `get_current_user`, `get_db`, `require_admin` Depends 함수 (✅ 2026-05-29)
- [x] `app/api/v1/endpoints/auth.py` (✅ 2026-05-29)
  - [x] `POST /auth/login` — 이메일/비밀번호 로그인 → Access + Refresh Token 반환
  - [x] `POST /auth/refresh` — Refresh Token으로 Access Token 갱신
  - [x] `POST /auth/logout` — 로그아웃 (클라이언트 토큰 삭제)
  - [x] `GET  /auth/me` — 현재 사용자 정보 조회
- [x] 초기 ADMIN 사용자 seed 스크립트 작성 (`scripts/init_user.py`) (✅ 2026-05-29)

### 1-3. CRUD 기반 클래스
- [x] `crud/base.py` — CRUDBase 제네릭 클래스 (get, get_multi, create, update, remove) (✅ 2026-05-29)
- [x] `crud/crud_customer.py` (✅ 2026-05-29)
- [x] `crud/crud_project.py` (✅ 2026-05-29)
- [x] `crud/crud_inventory.py` (server + part 분기) (✅ 2026-05-29)
- [x] `crud/crud_part.py` (✅ 2026-05-29)
- [x] `crud/crud_address.py` (✅ 2026-05-29)

### 1-4. API 엔드포인트 — 고객사
- [x] `GET    /api/v1/customers` — 목록 (검색/페이지네이션) (✅ 2026-05-29)
- [x] `GET    /api/v1/customers/{id}` (✅ 2026-05-29)
- [x] `POST   /api/v1/customers` (✅ 2026-05-29)
- [x] `PATCH  /api/v1/customers/{id}` (✅ 2026-05-29)
- [x] `DELETE /api/v1/customers/{id}` (soft delete) (✅ 2026-05-29)

### 1-5. API 엔드포인트 — 프로젝트
- [x] `GET    /api/v1/projects` — 목록 (status, customer_id 필터) (✅ 2026-05-29)
- [x] `GET    /api/v1/projects/{id}` — 납품품목(서버+파트) + 주소 포함 상세 (✅ 2026-05-29)
- [x] `POST   /api/v1/projects` (✅ 2026-05-29)
- [x] `PATCH  /api/v1/projects/{id}` (✅ 2026-05-29)
- [x] `DELETE /api/v1/projects/{id}` (soft delete) (✅ 2026-05-29)

### 1-6. API 엔드포인트 — 납품목록(재고)
- [x] `GET    /api/v1/inventory` — 목록 (category, status, location, search 필터) (✅ 2026-05-29)
- [x] `GET    /api/v1/inventory/{id}` (✅ 2026-05-29)
- [x] `POST   /api/v1/inventory` — 단건 입고 등록 (✅ 2026-05-29)
- [x] `POST   /api/v1/inventory/bulk` — 동일사양 다건 입고 복사 (✅ 2026-05-29)
- [x] `PATCH  /api/v1/inventory/{id}` (✅ 2026-05-29)
- [x] `DELETE /api/v1/inventory/{id}` (soft delete) (✅ 2026-05-29)

### 1-7. API 엔드포인트 — 파트재고
- [x] `GET    /api/v1/parts` — 목록 (category 필터) (✅ 2026-05-29)
- [x] `GET    /api/v1/parts/{id}` — 사용내역(PartUsage) 포함 상세 (✅ 2026-05-29)
- [x] `POST   /api/v1/parts` (✅ 2026-05-29)
- [x] `POST   /api/v1/parts/{id}/usage` — 사용내역 등록 (✅ 2026-05-29)
- [x] `PATCH  /api/v1/parts/{id}/qty` — 수량 수정 (ADMIN 승인 요청) (✅ 2026-05-29)
- [x] `GET    /api/v1/approvals` — 승인 대기 목록 (ADMIN only) (✅ 2026-05-29)
- [x] `POST   /api/v1/approvals/{id}/approve` — 승인 (ADMIN only) (✅ 2026-05-29)
- [x] `POST   /api/v1/approvals/{id}/reject` — 반려 (ADMIN only) (✅ 2026-05-29)

### 1-8. API 엔드포인트 — 납품주소
- [x] `GET    /api/v1/addresses` — 고객사별 목록 (✅ 2026-05-29)
- [x] `POST   /api/v1/addresses` (✅ 2026-05-29)
- [x] `PATCH  /api/v1/addresses/{id}` (✅ 2026-05-29)
- [x] `DELETE /api/v1/addresses/{id}` (✅ 2026-05-29)

### 1-9. API 엔드포인트 — Dell Warranty
- [x] `services/dell_warranty.py` — Dell TechDirect API 연동 서비스 (✅ 2026-05-29)
- [x] `GET    /api/v1/warranty/{serial_no}` — S/N으로 Warranty 조회 (✅ 2026-05-29)
- [x] `POST   /api/v1/warranty/sync/{inventory_id}` — 특정 서버 Warranty 강제 동기화 (✅ 2026-05-29)

### 1-10. 대시보드 API
- [x] `GET    /api/v1/dashboard/kpi` — 입고수/납품예정/프로젝트수/납품완료수 (✅ 2026-05-29)
- [x] `GET    /api/v1/dashboard/customer-delivery` — 고객사별 상태별 납품 현황 (✅ 2026-05-29)
- [x] `GET    /api/v1/dashboard/parts-summary` — 파트재고 도넛 데이터 (✅ 2026-05-29)

---

## Phase 2 — 프론트엔드 코어

### 2-1. 공통 컴포넌트
- [x] `AppLayout.vue` — 사이드바(240px) + 헤더(55px) + 콘텐츠 영역 레이아웃 (✅ 2026-05-29)
- [x] `AppSidebar.vue` — MAIN 7개 + OPS 4개 네비게이션 + 활성 상태 + 배지 (✅ 2026-05-29)
- [x] `AppHeader.vue` — breadcrumb + 전역검색 + SYS OK + 사용자 아바타 (✅ 2026-05-29)
- [x] `AppBadge.vue` — status prop → 자동 색상 배지 (STATUS 정의 기반) (✅ 2026-05-29)
- [x] `AppTable.vue` — 컬럼 정의 + 정렬 + 로딩 스켈레톤 + 빈 상태 (✅ 2026-05-29)
- [x] `AppModal.vue` — 기본 모달 래퍼 (Teleport to body) (✅ 2026-05-29)
- [x] `AppButton.vue` — primary/secondary/ghost variant + loading 상태 (✅ 2026-05-29)
- [x] `AppSearch.vue` — debounce(300ms) 검색 인풋 (✅ 2026-05-29)
- [x] `AppPagination.vue` (✅ 2026-05-29)

### 2-2. 라우터 구성
- [x] `router/index.ts` — History 모드, 인증 Navigation Guard (✅ 2026-05-29)
- [x] 각 페이지 lazy import (code splitting) (✅ 2026-05-29)
- [x] 비인증 접근 시 `/login` 리다이렉트 (✅ 2026-05-29)

### 2-3. 인증 Store + 페이지
- [x] `stores/auth.ts` — 로그인/로그아웃/토큰 관리 (localStorage) (✅ 2026-05-29)
- [x] `LoginPage.vue` — 이메일/비밀번호 폼 (✅ 2026-05-29)
- [x] Axios 인터셉터 — 401 시 자동 토큰 갱신 or 로그인 이동 (✅ 2026-05-29)

### 2-4. UI Store
- [x] `stores/ui.ts` — 사이드바 접힘/열림, 전역 toast 알림 (✅ 2026-05-29)
- [x] Toast 알림 컴포넌트 (success/error/warning) (✅ 2026-05-29)

---

## Phase 3 — 도메인 기능 구현

### 3-1. 대시보드
- [x] `DashboardPage.vue` (✅ 2026-05-29)
- [x] KPI 카드 4개 (입고/납품예정/프로젝트진행/납품완료) — 클릭 시 해당 페이지 필터 이동 (✅ 2026-05-29)
- [x] 고객사별 납품 현황 스택바 차트 (Vanilla SVG/CSS 기반 완벽 구현) (✅ 2026-05-29)
- [x] 납품이력 최근 5건 리스트 (✅ 2026-05-29)
- [x] 파트재고 도넛차트 + 범례 (Vanilla SVG/CSS 기반 완벽 구현) (✅ 2026-05-29)

### 3-2. 고객사 관리
- [x] 신규 등록 / 수정 모달 및 Soft Delete (✅ 2026-05-29)
- [x] 상태 토글 (활성/비활성) (✅ 2026-05-29)

### 3-3. 프로젝트 관리
- [x] `ProjectsPage.vue` — 마스터 행 리스트 (접힘/펼침 toggle) (✅ 2026-05-29)
- [x] 펼침 시: 납품 품목 (서버 목록 + 파트 목록) + 주소 섹션 노출 (✅ 2026-05-29)
- [x] 서버 `상세정보` 버튼 → 납품이력 페이지 해당 프로젝트 필터 이동 (✅ 2026-05-29)
- [x] 파트 `상세정보` 버튼 → 파트재고 페이지 연결 (✅ 2026-05-29)
- [x] 프로젝트 등록 모달 (Location 클릭 → 주소 선택) (✅ 2026-05-29)
- [x] `ProjectItemsPanel.vue` — 확장 패널 컴포넌트 (✅ 2026-05-29)

### 3-4. 납품목록 (서버 인벤토리)
- [x] `InventoryPage.vue` (✅ 2026-05-29)
- [x] KPI 2개 (가용재고 / 예약) (✅ 2026-05-29)
- [x] 테이블 (입고날짜/시리얼태그/구분/모델/Status) + 필터 (CAT/LOC) (✅ 2026-05-29)
- [x] 시리얼태그 클릭 → `category` 분기 → ServerDetailModal or PartDetailModal (✅ 2026-05-29)
- [x] `ServerDetailModal.vue` (✅ 2026-05-29)
  - [x] 담당자/연락처/프로젝트명/호스트명 (✅ 2026-05-29)
  - [x] Warranty (Dell API 자동 조회 버튼 + 자동 표시) (✅ 2026-05-29)
  - [x] IP정보 (서비스/MGMT) (✅ 2026-05-29)
  - [x] 모델명 / S/N / CPU / MEM / DISK1·2 / NIC1·2 / Firmware / 주소 (✅ 2026-05-29)
  - [x] HISTORY 섹션 (텍스트 에리어) (✅ 2026-05-29)
  - [x] 프로젝트 선택 → 담당자/연락처/주소 자동 입력 (✅ 2026-05-29)
- [x] `PartDetailModal.vue` (✅ 2026-05-29)
  - [x] 담당자/연락처/프로젝트명/구분 (✅ 2026-05-29)
  - [x] Warranty = 구매일 + 1년 자동 계산 표시 (✅ 2026-05-29)
  - [x] 파트명/수량/주소 (✅ 2026-05-29)
  - [x] HISTORY (추가 장착 시리얼 목록) (✅ 2026-05-29)
- [x] 입고 등록 모달 (단건 + 동일사양 복사) (✅ 2026-05-29)
- [x] `BarcodeScanner.vue` — 카메라 스캔 -> 시리얼태그 자동 입력 (✅ 2026-05-29)

### 3-5. 파트재고
- [x] `PartsPage.vue` (✅ 2026-05-29)
- [x] 테이블 (구분/품목/수량/상태/위치) (✅ 2026-05-29)
- [x] 품목 클릭 → `PartHistoryModal.vue` (✅ 2026-05-29)
  - [x] 현재 수량 + 수정 버튼 (ADMIN role만 활성화) (✅ 2026-05-29)
  - [x] 수량 수정 시 → 승인 요청 API 호출 → "승인 대기" 표시 (✅ 2026-05-29)
  - [x] 사용 내역 테이블 (사용날짜/고객사/Location/사유) (✅ 2026-05-29)
- [x] 파트 등록 모달 (✅ 2026-05-29)

### 3-6. 납품이력
- [x] `DeliveriesPage.vue` (✅ 2026-05-29)
- [x] KPI 4개 (가용재고/예약/납품완료/RMA) (✅ 2026-05-29)
- [x] 테이블 (납품완료날짜/시리얼태그/구분/모델/Status/Warranty/IN DATE/ACT) (✅ 2026-05-29)
- [x] 시리얼태그 클릭 → ServerDetailModal / PartDetailModal (✅ 2026-05-29)
- [x] 바코드 스캔 버튼 + 입고 등록 (✅ 2026-05-29)

### 3-7. 납품주소
- [x] `AddressesPage.vue` (✅ 2026-05-29)
- [x] 테이블 (고객사/Location/주소/납품건수/최근납품일/지도 버튼) (✅ 2026-05-29)
- [x] 주소 등록/수정 모달 (✅ 2026-05-29)
- [x] 지도 버튼 → 카카오맵/네이버지도 주소 검색 팝업 (선택) (✅ 2026-05-29)

---

## Phase 4 — 통합 연동 및 고급 기능

### 4-1. Warranty 수기 등록
- [x] `services/dell_warranty.py` Dell API 연동 → 수기 등록 방식으로 변경 (✅ 2026-06-01)
- [x] 서버 상세 팝업 — 시작일/종료일 직접 입력 폼 + 저장/삭제 버튼 (✅ 2026-06-01)
- [x] `PUT /api/v1/warranty/server/{id}` — 수기 Upsert 엔드포인트 (✅ 2026-06-01)
- [x] 워런티 만료 D-30일 이내 시 badge amber 강조, 만료 시 red 표시 (✅ 2026-06-01)

### 4-2. Admin 승인 워크플로우
- [x] 파트 수량 수정 → Approval 레코드 생성 (PENDING) (✅ 2026-06-01)
- [x] 헤더 알림 아이콘에 승인 대기 건수 표시 (✅ 2026-06-01)
- [x] ADMIN 전용 승인 처리 페이지 — `ApprovalsPage.vue` (✅ 2026-06-01)
- [x] 승인/반려 후 수량 자동 반영 + AuditLog 기록 (✅ 2026-06-01)

### 4-3. 감사로그 (AuditLog)
- [x] 모든 CUD(Create/Update/Delete) 작업 시 자동 로그 기록 — Customer/Server/Project (✅ 2026-06-01)
- [x] `services/audit.py` 공통 유틸 함수 (✅ 2026-06-01)
- [x] 감사로그 조회 페이지 (ADMIN only) — `AuditLogsPage.vue` (✅ 2026-06-01)
- [x] `GET /api/v1/audit-logs` — 필터: 자원타입/Action/날짜범위 (✅ 2026-06-01)

### 4-4. 전역 검색
- [x] `GET /api/v1/search?q=` — S/N, 고객사명, 납품번호, 모델명 통합 검색 (✅ 2026-06-01)
- [x] 헤더 검색바 → 결과 드롭다운 (카테고리별 그룹핑) (✅ 2026-06-01)

### 4-5. 바코드 스캔
- [x] `BarcodeScanner.vue` — `getUserMedia` + `jsQR` 라이브러리 (✅ 2026-06-01)
- [x] 스캔 결과 → 시리얼태그 필드 자동 입력 (✅ 2026-06-01)
- [x] 미지원 브라우저 fallback (수동 입력) (✅ 2026-06-01)

### 4-6. 사용자 관리 및 버그 수정 (Admin)
- [x] `User` 스키마, `crud_user.py`, API 엔드포인트 구현 (✅ 2026-06-01)
- [x] 프론트엔드 `UsersPage.vue` 및 사이드바 연동 (✅ 2026-06-01)
- [x] `CRUDBase.update` DB 필드 누락 버그 수정 (모든 편집 기능 정상화) (✅ 2026-06-01)
- [x] 백엔드 Pydantic `EmailStr` 모듈 에러 이슈 및 API 버그 수정 (✅ 2026-06-01)

---

## Phase 5 — Docker & 배포

### 5-1. Dockerfile 작성
- [x] `frontend/Dockerfile` — Node 빌드 + Nginx 서빙 (multi-stage) (✅ 2026-06-01)
- [x] `backend/Dockerfile` — Python slim + uvicorn (✅ 2026-06-01)

### 5-2. Docker Compose
- [x] `infra/docker-compose.yml` — 개발 환경 (hot reload) (✅ 2026-06-01)
- [x] `infra/docker-compose.prod.yml` — 운영 환경 (볼륨 마운트, 재시작 정책) (✅ 2026-06-01)
  - [x] services: frontend, backend, db (PostgreSQL)
  - [x] volumes: postgres_data → Synology NAS 마운트 경로 (`/volume1/docker/portainer/`)

### 5-3. Nginx 설정
- [x] `frontend/nginx.conf` — Nginx를 프론트 컨테이너 내부로 통합하여 복잡성 해결 (✅ 2026-06-01)
  - [x] `/` → frontend (Vue3 빌드 정적파일)
  - [x] `/api/` → backend (FastAPI)
  - [x] gzip 압축, 캐시 헤더 설정 완료

### 5-4. Makefile 자동화
- [x] `Makefile` 작성 완료 (dev, build, push, prod, migrate, seed 등 명령 완비) (✅ 2026-06-01)

### 5-5. Portainer Stack 배포 가이드 제공
- [x] Synology NAS Private Registry 이미지 등록 확인
- [x] Portainer Stack YAML 작성 (docker-compose.prod.yml 기반)
- [x] Nginx Proxy Manager — 도메인/SSL 설정 가이드 제공 (✅ 2026-06-01)
- [x] 초기 DB seed 실행 (ADMIN 계정 + 기초 데이터)
- [x] 서비스 헬스체크 확인

---

## 📝 완료 이력

| 날짜 | Phase | 내용 | 담당 |
|---|---|---|---|
| 2026-05-29 | Phase 1~3 | 기본 골격 및 CRUD API, 프론트엔드 핵심 UI 개발 완료 | AI |
| 2026-06-01 | Phase 4 | 워런티 직접 등록, 승인 워크플로우, 전역 검색, 폰 카메라 바코드 연동 | AI |
| 2026-06-01 | Phase 5 | Dockerfile/Nginx 구성, 배포 스크립트 작성 및 Portainer 설정 | AI |
| 2026-06-01 | Phase 4/5 | 최고관리자용 계정 생성/권한 관리 기능 추가, 백엔드 업데이트 버그 수정, NPM 내부망 SSL 인증서 가이드 작성 | AI |

---

## 🚫 블로킹 이슈

| 번호 | 내용 | 해결 방법 | 상태 |
|---|---|---|---|
| - | - | - | - |

---

## 💡 추후 고려 사항 (백로그)

- [ ] RMA 페이지 구현
- [ ] 리포트 페이지 (PDF 출력, 엑셀 다운로드)
- [ ] 다국어(i18n) 지원 (영문 UI)
- [ ] 이메일 알림 (Warranty 만료 D-30 자동 알림)
- [ ] 모바일 반응형 최적화
- [ ] 프론트엔드 테스트 (Vitest + Vue Test Utils)
- [ ] 백엔드 테스트 (pytest + httpx TestClient)
- [ ] CI/CD 파이프라인 (GitHub Actions)
- [ ] 카카오/네이버맵 주소 검색 연동

---

## Phase 6 — 제조사 워런티 자동 조회 (2026-10-02)

- [x] `warranty_parse.py` — 제조사 판별 / 날짜 해석 / HPE 결과(Initial Setup 제외) / Dell API 결과 해석 + 단위 테스트 11건 (✅ 2026-10-02)
- [x] `dell_warranty.py` — Mock 제거, TechDirect OAuth2 + asset-entitlements 실제 연동 (키 발급 후 실응답 검증 필요) (✅ 2026-10-02)
- [x] `warranty_lookups` 대기열 + `warranty_worker_statuses` 테이블, `warranties.service_level/detail` 추가 (alembic `a1b2c3d4e5f7`) (✅ 2026-10-02)
- [x] `/api/v1/warranty-lookups` — 조회 요청·결과·상태·Dell 확장 프로그램 대기/결과·재시도 (✅ 2026-10-02)
- [x] `warranty-worker` 컨테이너 (Playwright, HPE 포털 자동 로그인·조회, 캡차/MFA 시 LOGIN_REQUIRED) + GHCR 빌드 (✅ 2026-10-02)
- [x] 프론트: '워런티 조회' 메뉴, 서버 상세 '제조사 조회', 프로젝트 '서버 워런티 일괄 조회', 동일사양 입고 자동 조회 옵션 (✅ 2026-10-02)
- [x] Dell 조회 브라우저 확장 프로그램 (`tools/dell-warranty-extension`) (✅ 2026-10-02)
- [ ] 🚫 Dell TechDirect API 키 발급 후 실응답 검증 (대표님 서명 대기 중)
- [ ] HPE 조회 전용 계정으로 `worker.try_hpe_lookup` 실조회 확인 후 운영 배포
- [ ] 운영 배포: VERSION 올림 → main 푸시 → Portainer 재배포(warranty-worker 포함) → `alembic upgrade head`
- [x] 이력 검색 서버 연동용 읽기 API `/api/v1/integrations/warranties` (연동 토큰, 테스트 포함) (2026-11-25)
- [ ] 운영 배포: `INTEGRATION_TOKEN` 설정 후 검색 서버 장비 대장에서 확인

## v2.0.0 — PO 없이 먼저 불출한 파트 출고 자동 연결 (2026-11-27)

- [x] `po_link.py` — PO 번호 정규화(공백 제거·대문자) 비교, 출고 저장 시 정규화 (마이그레이션 없음: 비교 시 DB 값도 같은 규칙으로 변환)
- [x] PO 번호 변경 시(임시번호 → 실제 PO 첨부, 프로젝트 수정) 출고 기록·승인 대기 요청 PO 승계
- [x] `/projects/{id}/part-usages` + 프로젝트 펼침/상세 '이 PO로 출고된 파트' (승인 대기 / 출고 완료)
- [x] 불출 화면 안내 문구, 사용설명서 'PO 없이 먼저 불출하기', 테스트 5건
- [ ] (보류) 출고 이력에서 PO 번호 수정 — 번호 오타 대응

## v2.1.0 — 분기 파트 재고 보고 메일 · 파트 목록 정렬 (2026-12-16)

- [x] `mailer.py` — 회사 메일 서버(SMTP, starttls/ssl/none) 발송, 계정은 환경변수로만
- [x] `part_report.py` — 품목별(구분·모델·파트넘버) 상태별 수량 xlsx 생성, 3·6·9·12월 마지막 금요일 09시 발송 스케줄러(backend lifespan)
- [x] `report_dispatches` 테이블 (alembic `a9d4c2e8f1b3`) — 분기당 1회 발송 보장(worker 2개 중복 방지), 실패 재시도 30분 간격 최대 3회
- [x] `/parts/report/xlsx`(다운로드) · `/parts/report/status` · `/parts/report/send`(관리자 수동 발송)
- [x] 파트 재고 화면: 열 머리글 정렬(구분·모델명·파트넘버·수량·상태·보관 위치, 서버 정렬), 엑셀 다운로드, 재고 보고 메일 창
- [x] 테스트 9건 (일정 계산, 집계·엑셀, 중복 방지, 재시도)
- [x] 프로젝트 관리: 연도 드롭다운 (납품일정 기준, 없으면 등록일 / 기본 올해) — `/projects/years`, `year` 파라미터, 상태 탭 건수도 연도 반영
- [ ] 운영 배포: Portainer 에 SMTP_* 환경변수 → 재배포 → `alembic upgrade head` → '지금 발송'으로 support@ezenuri.com 수신 확인

## v2.3.2 — 표 줄바꿈 정리, 감사 로그 개편 (2026-12-30)

- [x] 표 머리글·날짜·상태 배지가 두 줄로 꺾이던 문제 (워런티 조회, 파트이력, 승인, 프로젝트)
- [x] 감사 로그: 한 줄로 접어 보이고 누르면 펼침, 작업자·대상 이름 표시, 항목 이름 한글화
- [x] 수정 기록에 저장한 항목의 이전 값을 모두 남김 (예전 기록은 "이전 값 기록 없음"으로 표시)

## v2.3.1 — NAS 로그인 수정 (2026-12-30)

- [x] 일반 NAS 계정이 "권한 없음"으로 거절되던 문제 (DSM 이 모르는 앱 이름을 보내던 것)
- [x] 비밀번호가 틀렸을 때 "NAS 에 연결할 수 없음"으로 안내되던 문제 (응답 대기 시간)

## v2.3.0 — NAS 계정 로그인 (2026-12-30)

- [x] NAS(DSM 7) 계정으로 로그인 (`NAS_AUTH_URL` 을 넣어야 켜짐), 2단계 인증, 첫 로그인은 관리자 활성화 후 사용
- [x] 로그인 5회 실패 시 15분 잠금
- [x] 사용자 삭제 시 이력과 담당자 이름 보존, 수동 계정 일괄 정리 (비상용 관리자 1개 유지)
- [ ] 운영: 8070 외부 차단 → NAS_AUTH_URL 설정 → 관리자 NAS 로그인 확인 → 수동 계정 정리

## v2.2.3 — 로그인 화면 정리 (2026-12-30)

- [x] 로그인 화면의 개발용 계정 안내 문구 삭제

## v2.2.2 — 전체 글자 크기 확대 (2026-12-30)

- [x] 전 화면 글자 약 20~30% 확대 (크기 기준은 `frontend/tailwind.config.ts` 의 fontSize, 기본 14px → 16px)
- [x] 사이드바·헤더·대시보드 열·차트 글자와 여백을 함께 확대, 숫자 글꼴의 한글 표기 수정
- [x] 좁은 화면(1680px 미만) 대시보드 2단 배치, 헤더 넘침 방지 (1440px 미만 상태 표시등, 1600px 미만 시계 숨김)

## v2.2.1 — 운영 반영 후속 수정 · 정렬 · 서버 상세 (2026-12-16)

- [x] 기동 시 `alembic upgrade head` 자동 실행 (report_dispatches 누락 500 해소)
- [x] `/projects/docs-root` 422 (라우트 순서) 수정
- [x] 재고 보고 수동 발송 실패 시 실제 SMTP 오류가 가려지던 문제 수정
- [x] 전 메뉴 목록 열 정렬 (서버 정렬 7개 목록, 화면 정렬 4개 목록), 고객사·납품목록 정렬 무시 버그 수정
- [x] 납품이력: 시리얼·모델·상태 클릭 시 서버 상세 (프로젝트·고객사·납품지·워런티·AMS 스펙·Dell 출고 구성)
- [x] Dell asset-components 실제 응답 확인 (운영 키로 출고 구성 조회 정상)
- [x] 메일 TLS 협상 실패 시 구형 TLS 허용으로 재시도 (Cafe24 SMTP 발송 확인), 실패 시 점검 안내 메시지
- [x] 수동 발송이 SENDING 에 멈춘 기록은 10분 뒤 FAILED 로 자동 정리
- [x] 보고 엑셀 열 폭을 내용 길이에 맞춤 (최대 60)
- [x] 상세 팝업 버튼 넘침, 파트이력 줄바꿈, Dell 구성표 머리글 줄바꿈 수정
- [x] 화면 버전 표기 v2.2.1 (VERSION 파일)

## v2.2.0 — 관제형 UI 개편 1단계 · 다크/라이트 테마 (2026-12-16)

- [x] 디자인 토큰(`--c-*`) + Tailwind 토큰 색(bg·surface·line·ink·brand), 다크 기본 · 라이트 전환(헤더 버튼, localStorage 기억)
- [x] 기존 화면 라이트 색 클래스 다크 보정 CSS 자동 생성 (`frontend/scripts/gen-dark-remap.cjs` → `theme-dark-remap.css`)
- [x] 사이드바 그룹 재구성(MONITOR·ASSETS·OPERATIONS·ADMIN·SHORTCUT), 헤더 상태 표시등(API·DB·Dell·HPE·메일)·시계·Ctrl+K 검색
- [x] 공통 컴포넌트(표·버튼·모달·배지·탭·페이지·검색창) 토큰 기반 재디자인, 로그인 화면 다듬기
- [x] 대시보드 재구성: KPI 6종(미니 추이), 월별 납품 추이, 서버 상태 도넛, 워런티 만료 D-day, 고객사별 막대, 파트 타일, 승인 대기, 최근 작업 기록, 진행중 프로젝트 진척
- [x] API `/dashboard/overview`(연도별 집계) · `/dashboard/health`(상태 표시등), 테스트 2건
- [x] 2단계: 표 밀도(행 여백 축소, 행 버튼 소형화, 삭제 버튼 연한 경고색), 프로젝트 표 여백·배지 정리
- [x] 2단계: 납품목록 서버 상세 팝업 사양 영역 재구성(항목/값 목록, 네트워크·펌웨어 분리, 제목에 시리얼), 잘못된 "담당자/연락처" 표기 수정
- [x] 2단계: 파트 상세 "보증 없음 까지" 문구 수정, AppButton 의 class 여백·글자 크기 지정이 무시되던 문제 수정
