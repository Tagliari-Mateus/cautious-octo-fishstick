import pytest

from app.domain.errors import InsufficientAreaError, InvalidInputError
from app.domain.sizing import calculate_module_count, calculate_peak_power, size_array

BILLABLE = 1595 / 6 - 50  # 215,83 kWh/mês
HSP = 3.98


def test_case_study_quadro_4(module_585):
    sizing = size_array(BILLABLE, HSP, 0.78, module_585, available_area_m2=30)

    assert sizing.peak_power_kwp == pytest.approx(2.32, abs=0.005)
    assert sizing.required_modules == 4
    assert sizing.module_count == 4
    assert sizing.installed_power_kwp == pytest.approx(2.34)
    assert sizing.occupied_area_m2 == pytest.approx(9.2)
    assert sizing.area_limited is False
    assert sizing.coverage_ratio > 1


@pytest.mark.parametrize(
    ("performance_ratio", "modules", "installed_kwp"),
    [(0.70, 5, 2.925), (0.74, 5, 2.925), (0.78, 4, 2.34), (0.80, 4, 2.34)],
)
def test_sensitivity_to_performance_ratio_tabela_1(
    module_585, performance_ratio, modules, installed_kwp
):
    sizing = size_array(BILLABLE, HSP, performance_ratio, module_585, available_area_m2=30)
    assert sizing.module_count == modules
    assert sizing.installed_power_kwp == pytest.approx(installed_kwp)


def test_module_count_threshold_around_0_7725(module_585):
    assert size_array(BILLABLE, HSP, 0.772, module_585, 30).module_count == 5
    assert size_array(BILLABLE, HSP, 0.773, module_585, 30).module_count == 4


def test_ceil_is_robust_to_float_noise():
    # 2,34 kWp / 585 W = exatamente 4 módulos, mesmo com ruído de ponto flutuante.
    assert calculate_module_count(2.34, 585) == 4
    # Ruído abaixo da tolerância não cria um módulo extra; excedente real, sim.
    assert calculate_module_count(0.5850000001, 585) == 1
    assert calculate_module_count(0.5851, 585) == 2


def test_area_limits_the_array(module_585):
    sizing = size_array(BILLABLE, HSP, 0.78, module_585, available_area_m2=5)
    assert sizing.required_modules == 4
    assert sizing.module_count == 2
    assert sizing.area_limited is True
    assert sizing.coverage_ratio == pytest.approx(1.17 / 2.3175, abs=0.001)
    assert any(s.code == "area_adjustment" for s in sizing.steps)


def test_area_too_small_raises(module_585):
    with pytest.raises(InsufficientAreaError):
        size_array(BILLABLE, HSP, 0.78, module_585, available_area_m2=2)


@pytest.mark.parametrize(
    ("billable", "hsp", "pr"),
    [(0, 3.98, 0.78), (200, 0, 0.78), (200, 3.98, 0), (200, 3.98, 1.2)],
)
def test_invalid_inputs(billable, hsp, pr):
    with pytest.raises(InvalidInputError):
        calculate_peak_power(billable, hsp, pr)
