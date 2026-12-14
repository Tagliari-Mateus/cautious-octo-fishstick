"""Fixtures compartilhadas: estudo de caso do TCC (Paranaguá/PR, bifásica a três condutores).

O histórico de consumo reconstrói o caso real: seis meses faturados pelo custo de
disponibilidade (50 kWh) e seis meses de consumo efetivo cuja média é 265,83 kWh.
A média sobre os doze meses seria 157,92 kWh, exatamente como relatado no TCC.
"""

from __future__ import annotations

from datetime import date

import pytest

from app.domain.entities import ConnectionType, IrradianceData, IrradianceSource, PVModule, Tariff
from app.domain.simulation import SimulationPremises
from app.infra.seed import load_inverter_entities, load_module_entities, load_tariff_entities

CASE_STUDY_CONSUMPTION = (50, 250, 50, 280, 50, 270, 50, 260, 50, 275, 50, 260)
PARANAGUA_MONTHLY_HSP = (5.43, 5.32, 4.45, 3.69, 3.00, 2.54, 2.56, 3.29, 3.32, 3.84, 4.89, 5.43)
PARANAGUA_LAT, PARANAGUA_LON = -25.52, -48.51


@pytest.fixture
def case_consumption() -> tuple[float, ...]:
    return CASE_STUDY_CONSUMPTION


@pytest.fixture
def case_connection() -> ConnectionType:
    return ConnectionType.TWO_PHASE_THREE_WIRES


@pytest.fixture
def paranagua_irradiance() -> IrradianceData:
    return IrradianceData(
        latitude=PARANAGUA_LAT,
        longitude=PARANAGUA_LON,
        monthly_hsp=PARANAGUA_MONTHLY_HSP,
        annual_hsp=3.98,
        source=IrradianceSource.USER_PROVIDED,
        source_description="SunData/CRESESB (estudo de caso do TCC)",
    )


@pytest.fixture
def module_585() -> PVModule:
    module = next(m for m in load_module_entities() if m.id == "ref-mono-585")
    assert module.power_wp == 585 and module.area_m2 == 2.3
    return module


@pytest.fixture
def inverter_catalog():
    return load_inverter_entities()


@pytest.fixture
def copel_tariff() -> Tariff:
    tariff = next(t for t in load_tariff_entities() if t.id == "copel-b1-2026")
    assert tariff.energy_tariff_brl_kwh == 1.0293
    return tariff


@pytest.fixture
def case_premises() -> SimulationPremises:
    """Premissas do Quadro 4 do TCC (economia bruta, sem Fio B)."""
    return SimulationPremises(
        installation_year=2026,
        performance_ratio=0.78,
        cost_per_kwp_brl=4600.0,
        apply_fio_b=False,
    )


@pytest.fixture
def today_year() -> int:
    return date.today().year
