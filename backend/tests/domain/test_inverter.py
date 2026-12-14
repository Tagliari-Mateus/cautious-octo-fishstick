import pytest

from app.domain.entities import ConnectionType, Inverter
from app.domain.errors import NoCompatibleInverterError
from app.domain.inverter import ThermalPremises, cell_temperature, select_inverter


def _inverter(**overrides) -> Inverter:
    base = dict(
        id="test",
        manufacturer="Teste",
        model="Genérico",
        nominal_ac_power_w=2000,
        max_dc_power_w=3000,
        max_dc_voltage_v=600,
        mppt_min_voltage_v=70,
        mppt_max_voltage_v=500,
        max_input_current_a=16,
        mppt_count=1,
        phases=1,
    )
    return Inverter(**{**base, **overrides})


def test_cell_temperature_noct_model():
    assert cell_temperature(40, 45, 1000) == pytest.approx(71.25)


def test_case_study_selects_2kw_inverter(module_585, inverter_catalog):
    selection = select_inverter(
        module_585, 4, inverter_catalog, ConnectionType.TWO_PHASE_THREE_WIRES
    )

    assert selection.inverter.id == "ref-inv-2k0"
    cfg = selection.configuration
    assert (cfg.modules_in_series, cfg.parallel_strings) == (4, 1)
    # Voc a 0 °C: 4 × 52,4 × (1 + 0,0025 × 25)
    assert cfg.voc_cold_v == pytest.approx(4 * 52.4 * 1.0625, rel=1e-6)
    # Vmp a 71,25 °C: 4 × 43,8 × (1 − 0,003 × 46,25)
    assert cfg.vmp_hot_v == pytest.approx(4 * 43.8 * (1 - 0.003 * 46.25), rel=1e-6)
    assert cfg.isc_per_mppt_a == pytest.approx(14.1)
    assert selection.dc_ac_ratio == pytest.approx(1.17)
    # O 1,5 kW foi avaliado e rejeitado antes (fator de sobredimensionamento alto).
    assert [e.inverter_id for e in selection.evaluations] == [
        "ref-inv-1k0",
        "ref-inv-1k5",
        "ref-inv-2k0",
    ]
    assert all(e.ratio_ok is False for e in selection.evaluations[:2])
    assert "Rejeitado" in selection.evaluations[0].reason


def test_five_modules_selects_3kw(module_585, inverter_catalog):
    selection = select_inverter(
        module_585, 5, inverter_catalog, ConnectionType.TWO_PHASE_THREE_WIRES
    )
    assert selection.inverter.id == "ref-inv-3k0"
    assert selection.dc_ac_ratio == pytest.approx(0.975)


def test_three_phase_inverter_rejected_on_single_phase_connection(module_585):
    catalog = [_inverter(phases=3)]
    with pytest.raises(NoCompatibleInverterError) as exc:
        select_inverter(module_585, 4, catalog, ConnectionType.SINGLE_PHASE)
    assert "incompatível com a ligação" in exc.value.details["evaluations"][0]

    selection = select_inverter(module_585, 4, catalog, ConnectionType.THREE_PHASE)
    assert selection.inverter.phases == 3


def test_short_string_below_mppt_window_is_rejected(module_585):
    catalog = [_inverter(nominal_ac_power_w=1000, max_dc_power_w=1500, mppt_min_voltage_v=90)]
    with pytest.raises(NoCompatibleInverterError) as exc:
        select_inverter(module_585, 2, catalog, ConnectionType.SINGLE_PHASE)
    assert "faixa MPPT" in exc.value.details["evaluations"][0]


def test_series_parallel_search_respects_voc_limit(module_585):
    """Com Vdc máx. de 200 V, 4 em série (222,7 V) falha e o algoritmo adota 2 × 2."""
    catalog = [
        _inverter(
            max_dc_voltage_v=200,
            mppt_min_voltage_v=60,
            mppt_max_voltage_v=180,
            max_input_current_a=30,
        )
    ]
    selection = select_inverter(module_585, 4, catalog, ConnectionType.SINGLE_PHASE)
    cfg = selection.configuration
    assert (cfg.modules_in_series, cfg.parallel_strings) == (2, 2)
    assert cfg.isc_per_mppt_a == pytest.approx(28.2)


def test_parallel_strings_are_distributed_across_mppts(module_585):
    catalog = [
        _inverter(
            max_dc_voltage_v=200,
            mppt_min_voltage_v=60,
            mppt_max_voltage_v=180,
            max_input_current_a=16,
            mppt_count=2,
        )
    ]
    selection = select_inverter(module_585, 4, catalog, ConnectionType.SINGLE_PHASE)
    assert selection.configuration.parallel_strings == 2
    assert selection.configuration.isc_per_mppt_a == pytest.approx(14.1)


def test_thermal_premises_change_voltages(module_585, inverter_catalog):
    cold = select_inverter(
        module_585,
        4,
        inverter_catalog,
        ConnectionType.SINGLE_PHASE,
        thermal=ThermalPremises(min_ambient_temp_c=-10, max_ambient_temp_c=45),
    )
    assert cold.configuration.voc_cold_v > 4 * 52.4 * 1.0625
    assert cold.max_cell_temperature_c == pytest.approx(45 + 31.25)


def test_empty_catalog_raises(module_585):
    with pytest.raises(NoCompatibleInverterError):
        select_inverter(module_585, 4, [], ConnectionType.SINGLE_PHASE)
