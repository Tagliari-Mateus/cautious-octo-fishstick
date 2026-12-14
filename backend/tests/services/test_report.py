import pytest

from app.infra.memory import InMemoryCatalogRepository, InMemoryIrradianceCache
from app.infra.seed import load_inverter_entities, load_module_entities, load_tariff_entities
from app.services.irradiance.local_atlas import LocalAtlasProvider
from app.services.irradiance.service import IrradianceService
from app.services.report import ReportService
from app.services.simulation_service import SimulationCommand, SimulationService
from tests.conftest import PARANAGUA_LAT, PARANAGUA_LON
from tests.services.fakes import FakeNasaProvider


@pytest.fixture
def outcome(case_consumption, case_connection, case_premises):
    catalog = InMemoryCatalogRepository(
        load_module_entities(), load_inverter_entities(), load_tariff_entities()
    )
    irradiance = IrradianceService(
        FakeNasaProvider(), LocalAtlasProvider(), InMemoryIrradianceCache()
    )
    service = SimulationService(catalog, irradiance, "ref-mono-585", "copel-b1-2026")
    return service.simulate(
        SimulationCommand(
            monthly_consumption_kwh=tuple(case_consumption),
            connection_type=case_connection,
            latitude=PARANAGUA_LAT,
            longitude=PARANAGUA_LON,
            available_area_m2=30,
            premises=case_premises,
        )
    )


def test_html_contains_memorial_and_premises(outcome):
    html = ReportService().render_html(outcome)
    assert "Memorial de cálculo" in html
    assert "Ef = Em − Ed" in html
    assert "265,83 − 50" in html
    assert "Bifásica a três condutores" in html
    assert "não substitui o projeto elétrico" in html.lower()


def test_pdf_is_generated(outcome):
    pytest.importorskip("weasyprint")
    pdf = ReportService().render_pdf(outcome)
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 10_000
