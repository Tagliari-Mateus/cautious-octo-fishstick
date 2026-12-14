"""Cliente de teste da API com dependências em memória (sem banco e sem rede)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_catalog_repository, get_irradiance_service
from app.infra.memory import InMemoryCatalogRepository, InMemoryIrradianceCache
from app.infra.seed import load_inverter_entities, load_module_entities, load_tariff_entities
from app.main import app
from app.services.irradiance.local_atlas import LocalAtlasProvider
from app.services.irradiance.service import IrradianceService
from tests.services.fakes import FakeNasaProvider


@pytest.fixture
def fake_provider() -> FakeNasaProvider:
    return FakeNasaProvider()


@pytest.fixture
def client(fake_provider):
    catalog = InMemoryCatalogRepository(
        load_module_entities(), load_inverter_entities(), load_tariff_entities()
    )
    irradiance = IrradianceService(fake_provider, LocalAtlasProvider(), InMemoryIrradianceCache())
    app.dependency_overrides[get_catalog_repository] = lambda: catalog
    app.dependency_overrides[get_irradiance_service] = lambda: irradiance
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def case_payload(case_consumption):
    return {
        "monthly_consumption_kwh": list(case_consumption),
        "connection_type": "two_phase_three_wires",
        "location": {"latitude": -25.52, "longitude": -48.51},
        "available_area_m2": 30,
        "premises": {"installation_year": 2026, "apply_fio_b": False},
    }
