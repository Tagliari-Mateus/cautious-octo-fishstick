"""Reprodução ponta a ponta do estudo de caso do TCC (Seção 4.2) pelo motor de cálculo."""

import pytest

from app.domain.entities import ConnectionType
from app.domain.errors import InsufficientConsumptionDataError
from app.domain.simulation import SimulationInput, SimulationPremises, run_simulation


@pytest.fixture
def case_input(
    case_consumption,
    case_connection,
    paranagua_irradiance,
    module_585,
    inverter_catalog,
    copel_tariff,
    case_premises,
):
    return SimulationInput(
        monthly_consumption_kwh=case_consumption,
        connection_type=case_connection,
        available_area_m2=30,
        irradiance=paranagua_irradiance,
        module=module_585,
        inverters=inverter_catalog,
        tariff=copel_tariff,
        premises=case_premises,
    )


def test_quadro_4_end_to_end(case_input):
    result = run_simulation(case_input)

    assert result.consumption.billable_consumption_kwh == pytest.approx(215.83, abs=0.01)
    assert result.array.peak_power_kwp == pytest.approx(2.32, abs=0.005)
    assert result.array.module_count == 4
    assert result.array.installed_power_kwp == pytest.approx(2.34)
    assert result.array.occupied_area_m2 == pytest.approx(9.2)
    assert result.inverter.inverter.id == "ref-inv-2k0"
    assert result.generation.first_year_kwh == pytest.approx(2651, abs=1)
    assert result.financial.first_year_compensated_kwh == pytest.approx(2590, abs=0.5)
    assert result.financial.first_year_gross_savings_brl == pytest.approx(2666, abs=1)
    assert result.financial.investment_brl == pytest.approx(10764)
    assert round(result.financial.simple_payback_years, 1) == 4.0


def test_memorial_exposes_every_stage(case_input):
    result = run_simulation(case_input)
    codes = [s.code for s in result.steps]
    for expected in (
        "average_consumption",
        "billable_consumption",
        "irradiance",
        "peak_power",
        "module_count",
        "installed_power",
        "occupied_area",
        "max_cell_temperature",
        "string_voc_cold",
        "string_vmp_hot",
        "string_isc",
        "dc_ac_ratio",
        "first_year_generation",
        "last_year_generation",
        "investment",
        "compensated_energy",
        "gross_savings",
        "simple_payback",
        "npv",
        "irr",
    ):
        assert expected in codes
    assert "fio_b_charge" not in codes  # premissas do Quadro 4: economia bruta


def test_warnings_inform_user(case_input):
    result = run_simulation(case_input)
    assert any("desconsiderados" in w for w in result.warnings)
    assert any("Excedente" in w for w in result.warnings)
    assert any("Fio B" in w for w in result.warnings)


def test_result_is_deterministic(case_input):
    """RNF02: entradas iguais produzem saídas iguais."""
    assert run_simulation(case_input) == run_simulation(case_input)


def test_area_limited_scenario(case_input):
    limited = SimulationInput(**{**case_input.__dict__, "available_area_m2": 5})
    result = run_simulation(limited)
    assert result.array.module_count == 2
    assert result.inverter.inverter.id == "ref-inv-1k0"
    assert any("comporta apenas" in w for w in result.warnings)


def test_all_minimum_months_propagates_domain_error(case_input):
    broken = SimulationInput(
        **{
            **case_input.__dict__,
            "monthly_consumption_kwh": (50,) * 12,
            "connection_type": ConnectionType.TWO_PHASE_THREE_WIRES,
        }
    )
    with pytest.raises(InsufficientConsumptionDataError):
        run_simulation(broken)


def test_approximate_irradiance_adds_warning(case_input, paranagua_irradiance):
    from dataclasses import replace

    approx = replace(paranagua_irradiance, is_approximate=True)
    result = run_simulation(SimulationInput(**{**case_input.__dict__, "irradiance": approx}))
    assert any("aproximados" in w for w in result.warnings)


def test_premises_defaults_match_tcc():
    premises = SimulationPremises(installation_year=2026)
    assert premises.performance_ratio == 0.78
    assert premises.degradation_rate == 0.005
    assert premises.analysis_years == 25
    assert premises.cost_per_kwp_brl == 4600
