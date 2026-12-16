"""
Dell 출고 구성(asset-components) 조회 — 서버 상세 화면용.

- 워런티 조회와 같은 TechDirect 키·토큰을 쓴다 (dell_warranty.dell_service).
- 출고 구성은 바뀌지 않으므로 서비스 태그별로 12시간 메모리에 캐시한다.
- 응답 형식은 실제 키로 검증 전이라, 키 이름을 너그럽게 읽고 모르는 형식이면 원문 일부를 함께 돌려준다.
"""
from __future__ import annotations

import logging
import time

import httpx

from app.core.config import settings
from app.services.dell_warranty import dell_service

logger = logging.getLogger(__name__)

_CACHE: dict[str, tuple[float, dict]] = {}
_TTL = 12 * 3600


class DellConfigError(Exception):
    """화면에 그대로 보여 줄 안내 메시지"""


def _g(d: dict, *keys):
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return None


def parse_components(body) -> dict:
    """asset-components 응답 → 화면용 요약. 목록·단건 둘 다 받는다."""
    asset = body[0] if isinstance(body, list) and body else body
    if not isinstance(asset, dict):
        raise DellConfigError("Dell 응답 형식을 알 수 없습니다.")
    if asset.get("invalid"):
        raise DellConfigError("Dell 에 없는 서비스 태그입니다.")
    comps = []
    for c in asset.get("components") or []:
        if not isinstance(c, dict):
            continue
        comps.append({
            "item_number": _g(c, "itemNumber"),
            "item_description": _g(c, "itemDescription"),
            "part_number": _g(c, "partNumber"),
            "part_description": _g(c, "partDescription"),
            "qty": _g(c, "partQuantity", "itemQuantity", "quantity"),
        })
    return {
        "service_tag": _g(asset, "serviceTag"),
        "system_description": _g(asset, "systemDescription", "productLineDescription"),
        "product_line": _g(asset, "productLineDescription"),
        "ship_date": _g(asset, "shipDate"),
        "country": _g(asset, "countryCode"),
        "components": comps,
    }


async def fetch_config(service_tag: str) -> dict:
    tag = service_tag.strip().upper()
    hit = _CACHE.get(tag)
    if hit and time.time() - hit[0] < _TTL:
        return hit[1]
    if not dell_service.configured:
        raise DellConfigError("Dell API 키가 설정되지 않았습니다 (DELL_API_CLIENT_ID/SECRET).")

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            token = await dell_service._get_token(client)
        except Exception as e:  # noqa: BLE001
            logger.exception("Dell TechDirect 토큰 발급 실패 (출고 구성)")
            raise DellConfigError(f"Dell API 토큰 발급 실패: {e}"[:300]) from e
        try:
            r = await client.get(
                settings.DELL_API_COMPONENTS_URL,
                params={"servicetag": tag},
                headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            )
        except httpx.HTTPError as e:
            logger.exception("Dell 출고 구성 조회 실패")
            raise DellConfigError(f"Dell API 연결 실패: {e}"[:300]) from e
    if r.status_code in (401, 403):
        raise DellConfigError("현재 Dell API 키에 출고 구성(asset-components) 조회 권한이 없습니다. "
                              "TechDirect 에서 해당 API 사용 신청이 필요할 수 있습니다.")
    if r.status_code == 404:
        raise DellConfigError("Dell 에서 이 서비스 태그의 구성 정보를 찾지 못했습니다.")
    if r.status_code >= 400:
        raise DellConfigError(f"Dell API 오류 (HTTP {r.status_code})")
    data = parse_components(r.json())
    _CACHE[tag] = (time.time(), data)
    logger.info("Dell 출고 구성 조회: %s, 구성품 %d개", tag, len(data["components"]))
    return data
