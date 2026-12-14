import pytest

from app.domain.errors import InvalidInputError
from app.domain.generation import annual_generation, estimate_generation, monthly_generation
from tests.conftest import PARANAGUA_MONTHLY_HSP


def test_first_year_generation_matches_quadro_4():
    estimate = estimate_generation(2.34, 3.98, PARANAGUA_MONTHLY_HSP, 0.78)
    assert estimate.first_year_kwh == pytest.approx(2651, abs=1)
    assert len(estimate.yearly_kwh) == 25


def test_degradation_follows_equation_4():
    estimate = estimate_generation(2.34, 3.98, PARANAGUA_MONTHLY_HSP, 0.78, degradation_rate=0.005)
    assert estimate.yearly_kwh[24] == pytest.approx(estimate.yearly_kwh[0] * 0.995**24)
    assert annual_generation(2.34, 3.98, 0.78, 0.005, 10) == pytest.approx(estimate.yearly_kwh[9])
    assert estimate.lifetime_kwh == pytest.approx(sum(estimate.yearly_kwh))


def test_monthly_generation_matches_figura_4():
    monthly = monthly_generation(2.34, PARANAGUA_MONTHLY_HSP, 0.78)
    assert monthly[0] == pytest.approx(307, abs=1)  # janeiro
    assert monthly[5] == pytest.approx(139, abs=1)  # junho
    assert monthly[11] == pytest.approx(307, abs=1)  # dezembro


def test_invalid_parameters():
    with pytest.raises(InvalidInputError):
        estimate_generation(2.34, 3.98, PARANAGUA_MONTHLY_HSP, 0.78, degradation_rate=1.5)
    with pytest.raises(InvalidInputError):
        estimate_generation(2.34, 3.98, PARANAGUA_MONTHLY_HSP, 0.78, years=0)
    with pytest.raises(InvalidInputError):
        monthly_generation(2.34, (4.0,) * 11, 0.78)
