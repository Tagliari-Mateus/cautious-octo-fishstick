import pytest

from app.domain.errors import InvalidInputError
from app.domain.financial import (
    analyze_financials,
    fio_b_share,
    internal_rate_of_return,
    net_present_value,
)
from app.domain.generation import estimate_generation
from app.domain.metrics import mape
from tests.conftest import PARANAGUA_MONTHLY_HSP

BILLABLE = 1595 / 6 - 50


@pytest.fixture
def yearly_generation():
    return estimate_generation(2.34, 3.98, PARANAGUA_MONTHLY_HSP, 0.78).yearly_kwh


def test_case_study_quadro_4_gross(copel_tariff, yearly_generation):
    analysis = analyze_financials(
        installed_power_kwp=2.34,
        yearly_generation_kwh=yearly_generation,
        billable_consumption_kwh_month=BILLABLE,
        tariff=copel_tariff,
        cost_per_kwp_brl=4600,
        discount_rate=0.10,
        installation_year=2026,
        apply_fio_b=False,
    )
    assert analysis.investment_brl == pytest.approx(10764)
    assert analysis.first_year_compensated_kwh == pytest.approx(2590, abs=0.5)
    assert analysis.first_year_surplus_kwh == pytest.approx(61, abs=1)
    assert analysis.first_year_gross_savings_brl == pytest.approx(2666, abs=1)
    assert analysis.first_year_net_savings_brl == analysis.first_year_gross_savings_brl
    assert round(analysis.simple_payback_years, 1) == 4.0
    assert analysis.npv_brl > 0
    assert analysis.irr is not None and analysis.irr > 0.10


@pytest.mark.parametrize(
    ("year", "share"),
    [(2022, 0.0), (2023, 0.15), (2024, 0.30), (2026, 0.60), (2028, 0.90), (2029, 1.0), (2040, 1.0)],
)
def test_fio_b_schedule_lei_14300(year, share):
    assert fio_b_share(year) == share


def test_fio_b_reduces_net_savings(copel_tariff, yearly_generation):
    analysis = analyze_financials(
        2.34, yearly_generation, BILLABLE, copel_tariff, 4600, 0.10, 2026, apply_fio_b=True
    )
    first = analysis.cash_flows[0]
    assert first.fio_b_share == 0.60
    assert first.fio_b_charge_brl == pytest.approx(first.compensated_kwh * 0.60 * 0.27)
    assert first.net_savings_brl == pytest.approx(first.gross_savings_brl - first.fio_b_charge_brl)
    assert analysis.cash_flows[3].fio_b_share == 1.0  # 2029
    assert analysis.net_payback_years > analysis.simple_payback_years
    assert any(s.code == "fio_b_charge" for s in analysis.steps)


def test_npv_and_irr_are_consistent():
    flows = [1000.0] * 5
    assert net_present_value(0.0, 4000, flows) == pytest.approx(1000)
    irr = internal_rate_of_return(4000, flows)
    assert irr is not None
    assert net_present_value(irr, 4000, flows) == pytest.approx(0, abs=1e-3)


def test_irr_is_none_when_never_recovered():
    assert internal_rate_of_return(1000, [-10.0] * 3) is None


def test_net_payback_interpolates(copel_tariff):
    analysis = analyze_financials(
        1.0, [1000.0] * 5, 100.0, copel_tariff, 2500, 0.0, 2030, apply_fio_b=False
    )
    # economia = 1000 kWh × 1,0293 = 1029,30/ano; retorno = 2500 / 1029,30 ≈ 2,43 anos
    assert analysis.net_payback_years == pytest.approx(2500 / 1029.3, abs=1e-6)


def test_invalid_inputs(copel_tariff, yearly_generation):
    with pytest.raises(InvalidInputError):
        analyze_financials(2.34, yearly_generation, BILLABLE, copel_tariff, 0, 0.1, 2026)
    with pytest.raises(InvalidInputError):
        analyze_financials(2.34, [], BILLABLE, copel_tariff, 4600, 0.1, 2026)


def test_mape_equation_6():
    assert mape([100, 200], [90, 220]) == pytest.approx(10.0)
    with pytest.raises(InvalidInputError):
        mape([0, 1], [1, 1])
    with pytest.raises(InvalidInputError):
        mape([1], [1, 2])
