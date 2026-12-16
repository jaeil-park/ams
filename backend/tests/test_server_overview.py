"""
서버 상세(overview)·Dell 출고 구성 파싱 테스트
실행: cd backend && python -m pytest tests/test_server_overview.py -q
"""

import asyncio
from datetime import date, datetime

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import models
from app.api.v1.endpoints import inventory
from app.db.base import Base
from app.services import dell_config


def test_parse_components_reads_dell_fields():
    body = [{
        "serviceTag": "J0757V3", "systemDescription": "PowerEdge R750xs", "productLineDescription": "POWEREDGE R750XS",
        "shipDate": "2026-11-12T00:00:00Z", "countryCode": "KR",
        "components": [{"itemNumber": "338-CBXX", "itemDescription": "Intel Xeon Silver 4314",
                        "partNumber": "ABC12", "partDescription": "PROC,4314", "partQuantity": 2}],
    }]
    d = dell_config.parse_components(body)
    assert d["system_description"] == "PowerEdge R750xs" and d["ship_date"].startswith("2026-11-12")
    assert d["components"] == [{"item_number": "338-CBXX", "item_description": "Intel Xeon Silver 4314",
                                "part_number": "ABC12", "part_description": "PROC,4314", "qty": 2}]


def test_parse_components_invalid_tag():
    with pytest.raises(dell_config.DellConfigError):
        dell_config.parse_components({"serviceTag": "XXX", "invalid": True})


def test_dell_config_without_key(monkeypatch):
    monkeypatch.setattr(dell_config.dell_service, "client_id", "")
    dell_config._CACHE.clear()
    with pytest.raises(dell_config.DellConfigError, match="키"):
        asyncio.run(dell_config.fetch_config("ABC1234"))


def test_overview_joins_project_customer_address_warranty():
    async def main():
        engine = create_async_engine("sqlite+aiosqlite://")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with async_sessionmaker(engine, expire_on_commit=False)() as db:
            db.add(models.Customer(id=1, code="C1", name="쿠팡FC"))
            db.add(models.Address(id=1, customer_id=1, location="YAN5", address="경기도 용인시"))
            db.add(models.Project(id=1, po_number="P0405607", name="INC4 이전", customer_id=1,
                                  scheduled_date=date(2026, 12, 16)))
            db.add(models.ServerInventory(id=1, serial_tag="J0757V3", category="SERVER", model="PowerEdge R750xs",
                                          vendor="DELL", status="DELIVERED", project_id=1, address_id=1,
                                          cpu_model="Xeon 4314", cpu_core=32))
            db.add(models.Warranty(server_id=1, start_date=date(2026, 11, 12), end_date=date(2029, 11, 23),
                                   source="DELL_API", service_level="ProSupport 4 Hour",
                                   detail={"ship_date": "2026-11-12"}, last_synced=datetime(2026, 12, 16)))
            await db.commit()
            res = await inventory.get_inventory_overview(id=1, db=db, current_user=None)
        await engine.dispose()
        return res.data

    d = asyncio.run(main())
    assert d["server"]["cpu_model"] == "Xeon 4314" and d["is_dell"] is True
    assert d["project"]["po_number"] == "P0405607" and d["customer"]["name"] == "쿠팡FC"
    assert d["address"]["location"] == "YAN5"
    assert d["warranty"]["service_level"] == "ProSupport 4 Hour" and d["warranty"]["ship_date"] == "2026-11-12"
