"""Seleção do inversor e verificação de compatibilidade elétrica (RF08).

Segundo ponto de decisão do fluxograma (Figura 3 do TCC). Para cada inversor do
catálogo, em ordem crescente de potência, avaliam-se as três condições de
Pinho e Galdino (2014):

1. a tensão de circuito aberto do arranjo na menor temperatura prevista não
   pode exceder a tensão máxima admitida pelo inversor;
2. a tensão de operação (Vmp) na maior temperatura de célula deve permanecer
   dentro da faixa de rastreamento do ponto de máxima potência (MPPT);
3. a corrente de curto-circuito por entrada não pode ultrapassar a corrente
   máxima admitida.

Complementarmente, verificam-se a compatibilidade de fases com a ligação da
unidade e a razão entre a potência CC do arranjo e a potência CA nominal do
inversor (fator de sobredimensionamento), usada para ordenar a escolha entre
os equipamentos eletricamente compatíveis.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.entities import ConnectionType, Inverter, PVModule
from app.domain.errors import InvalidInputError, NoCompatibleInverterError
from app.domain.memorial import CalculationStep, fmt

STC_TEMPERATURE_C = 25.0


@dataclass(frozen=True)
class ThermalPremises:
    """Premissas térmicas para avaliar os extremos de tensão do arranjo.

    Attributes:
        min_ambient_temp_c: menor temperatura ambiente prevista (Voc máxima).
        max_ambient_temp_c: maior temperatura ambiente prevista (Vmp mínima).
        irradiance_w_m2: irradiância usada na estimativa da temperatura de célula.
    """

    min_ambient_temp_c: float = 0.0
    max_ambient_temp_c: float = 40.0
    irradiance_w_m2: float = 1000.0


DEFAULT_THERMAL_PREMISES = ThermalPremises()


@dataclass(frozen=True)
class StringConfiguration:
    """Arranjo série/paralelo avaliado para um inversor."""

    modules_in_series: int
    parallel_strings: int
    voc_cold_v: float
    vmp_hot_v: float
    isc_per_mppt_a: float


@dataclass(frozen=True)
class CompatibilityCheck:
    """Resultado da avaliação de um inversor do catálogo, mantido para rastreabilidade."""

    inverter_id: str
    inverter_name: str
    nominal_ac_power_w: float
    dc_ac_ratio: float
    configuration: StringConfiguration
    phase_ok: bool
    dc_power_ok: bool
    ratio_ok: bool
    voc_ok: bool
    mppt_ok: bool
    current_ok: bool
    compatible: bool
    reason: str


@dataclass(frozen=True)
class InverterSelection:
    """Inversor selecionado, configuração de strings adotada e histórico das avaliações."""

    inverter: Inverter
    configuration: StringConfiguration
    dc_ac_ratio: float
    max_cell_temperature_c: float
    evaluations: tuple[CompatibilityCheck, ...]
    steps: tuple[CalculationStep, ...]


def cell_temperature(ambient_temp_c: float, noct_c: float, irradiance_w_m2: float) -> float:
    """Temperatura de célula pelo modelo NOCT: Tc = Ta + (NOCT − 20) × G / 800."""
    return ambient_temp_c + (noct_c - 20.0) * irradiance_w_m2 / 800.0


def string_voc_at(module: PVModule, modules_in_series: int, temp_c: float) -> float:
    """Tensão de circuito aberto da string corrigida para ``temp_c``."""
    factor = 1 + module.temp_coeff_voc_pct_per_c / 100 * (temp_c - STC_TEMPERATURE_C)
    return modules_in_series * module.voc_v * factor


def string_vmp_at(module: PVModule, modules_in_series: int, temp_c: float) -> float:
    """Tensão de máxima potência da string corrigida para ``temp_c``.

    Usa o coeficiente de Pmax como aproximação do coeficiente de Vmp.
    """
    factor = 1 + module.temp_coeff_pmax_pct_per_c / 100 * (temp_c - STC_TEMPERATURE_C)
    return modules_in_series * module.vmp_v * factor


def _arrangements(module_count: int) -> list[tuple[int, int]]:
    """Pares (série, paralelo) possíveis, priorizando strings mais longas."""
    return [
        (series, module_count // series)
        for series in range(module_count, 0, -1)
        if module_count % series == 0
    ]


def select_inverter(
    module: PVModule,
    module_count: int,
    inverters: Sequence[Inverter],
    connection_type: ConnectionType,
    thermal: ThermalPremises = DEFAULT_THERMAL_PREMISES,
    min_dc_ac_ratio: float = 0.8,
    max_dc_ac_ratio: float = 1.35,
) -> InverterSelection:
    """Seleciona o inversor de menor potência que satisfaz todas as restrições.

    Raises:
        NoCompatibleInverterError: nenhum equipamento do catálogo é compatível.
    """
    if module_count < 1:
        raise InvalidInputError("O arranjo precisa de ao menos um módulo.")
    if not inverters:
        raise NoCompatibleInverterError("O catálogo de inversores está vazio.")

    installed_power_w = module_count * module.power_wp
    max_cell_temp = cell_temperature(
        thermal.max_ambient_temp_c, module.noct_c, thermal.irradiance_w_m2
    )
    arrangements = _arrangements(module_count)

    evaluations: list[CompatibilityCheck] = []
    selected: tuple[Inverter, StringConfiguration, float] | None = None

    for inverter in sorted(inverters, key=lambda inv: (inv.nominal_ac_power_w, inv.id)):
        dc_ac_ratio = installed_power_w / inverter.nominal_ac_power_w
        phase_ok = connection_type.accepts_inverter_phases(inverter.phases)
        dc_power_ok = installed_power_w <= inverter.max_dc_power_w
        ratio_ok = min_dc_ac_ratio <= dc_ac_ratio <= max_dc_ac_ratio

        # Avalia os arranjos série/paralelo; adota o primeiro eletricamente válido.
        chosen: StringConfiguration | None = None
        first: StringConfiguration | None = None
        flags = (False, False, False)
        for series, parallel in arrangements:
            strings_per_mppt = math.ceil(parallel / inverter.mppt_count)
            configuration = StringConfiguration(
                modules_in_series=series,
                parallel_strings=parallel,
                voc_cold_v=string_voc_at(module, series, thermal.min_ambient_temp_c),
                vmp_hot_v=string_vmp_at(module, series, max_cell_temp),
                isc_per_mppt_a=strings_per_mppt * module.isc_a,
            )
            voc_ok = configuration.voc_cold_v <= inverter.max_dc_voltage_v
            mppt_ok = (
                inverter.mppt_min_voltage_v
                <= configuration.vmp_hot_v
                <= inverter.mppt_max_voltage_v
            )
            current_ok = configuration.isc_per_mppt_a <= inverter.max_input_current_a
            if first is None:
                first, flags = configuration, (voc_ok, mppt_ok, current_ok)
            if voc_ok and mppt_ok and current_ok:
                chosen, flags = configuration, (True, True, True)
                break

        assert first is not None  # há sempre ao menos o arranjo (N, 1)
        configuration = chosen or first
        voc_ok, mppt_ok, current_ok = flags
        compatible = phase_ok and dc_power_ok and ratio_ok and chosen is not None

        evaluations.append(
            CompatibilityCheck(
                inverter_id=inverter.id,
                inverter_name=inverter.display_name,
                nominal_ac_power_w=inverter.nominal_ac_power_w,
                dc_ac_ratio=dc_ac_ratio,
                configuration=configuration,
                phase_ok=phase_ok,
                dc_power_ok=dc_power_ok,
                ratio_ok=ratio_ok,
                voc_ok=voc_ok,
                mppt_ok=mppt_ok,
                current_ok=current_ok,
                compatible=compatible,
                reason=_describe(
                    inverter,
                    dc_ac_ratio,
                    phase_ok,
                    dc_power_ok,
                    ratio_ok,
                    voc_ok,
                    mppt_ok,
                    current_ok,
                    configuration,
                    min_dc_ac_ratio,
                    max_dc_ac_ratio,
                ),
            )
        )
        if compatible:
            selected = (inverter, configuration, dc_ac_ratio)
            break

    if selected is None:
        raise NoCompatibleInverterError(
            "Nenhum inversor do catálogo é compatível com o arranjo de "
            f"{module_count} módulo(s) de {fmt(module.power_wp, 0)} Wp.",
            details={"evaluations": [e.reason for e in evaluations]},
        )

    inverter, configuration, dc_ac_ratio = selected
    steps = (
        CalculationStep(
            code="max_cell_temperature",
            description="Temperatura máxima de célula (modelo NOCT)",
            equation="Tc = Ta,máx + (NOCT − 20) × G / 800",
            reference="Pinho e Galdino (2014)",
            substitution=(
                f"{fmt(thermal.max_ambient_temp_c, 1)} + ({fmt(module.noct_c, 1)} − 20) × "
                f"{fmt(thermal.irradiance_w_m2, 0)} / 800"
            ),
            result=max_cell_temp,
            unit="°C",
        ),
        CalculationStep(
            code="string_voc_cold",
            description="Tensão de circuito aberto do arranjo na menor temperatura",
            equation="Voc,arr = Ns × Voc × [1 + βVoc × (Ta,mín − 25)]",
            reference="RF08 (condição 1)",
            substitution=(
                f"{configuration.modules_in_series} × {fmt(module.voc_v)} × "
                f"[1 + ({fmt(module.temp_coeff_voc_pct_per_c, 3)}/100) × "
                f"({fmt(thermal.min_ambient_temp_c, 1)} − 25)] "
                f"≤ {fmt(inverter.max_dc_voltage_v, 0)}"
            ),
            result=configuration.voc_cold_v,
            unit="V",
        ),
        CalculationStep(
            code="string_vmp_hot",
            description="Tensão de operação do arranjo na maior temperatura de célula",
            equation="Vmp,arr = Ns × Vmp × [1 + βPmax × (Tc − 25)]",
            reference="RF08 (condição 2)",
            substitution=(
                f"{configuration.modules_in_series} × {fmt(module.vmp_v)} × "
                f"[1 + ({fmt(module.temp_coeff_pmax_pct_per_c, 3)}/100) × "
                f"({fmt(max_cell_temp, 2)} − 25)] ∈ "
                f"[{fmt(inverter.mppt_min_voltage_v, 0)}; {fmt(inverter.mppt_max_voltage_v, 0)}]"
            ),
            result=configuration.vmp_hot_v,
            unit="V",
        ),
        CalculationStep(
            code="string_isc",
            description="Corrente de curto-circuito por entrada MPPT",
            equation="Isc,arr = Np,mppt × Isc",
            reference="RF08 (condição 3)",
            substitution=(
                f"{math.ceil(configuration.parallel_strings / inverter.mppt_count)} × "
                f"{fmt(module.isc_a)} ≤ {fmt(inverter.max_input_current_a)}"
            ),
            result=configuration.isc_per_mppt_a,
            unit="A",
        ),
        CalculationStep(
            code="dc_ac_ratio",
            description="Fator de sobredimensionamento do inversor selecionado",
            equation="FDI = Pi / Pinv",
            substitution=(
                f"{fmt(installed_power_w, 0)} W / {fmt(inverter.nominal_ac_power_w, 0)} W "
                f"(faixa aceita: {fmt(min_dc_ac_ratio)} a {fmt(max_dc_ac_ratio)})"
            ),
            result=dc_ac_ratio,
            unit="",
        ),
    )

    return InverterSelection(
        inverter=inverter,
        configuration=configuration,
        dc_ac_ratio=dc_ac_ratio,
        max_cell_temperature_c=max_cell_temp,
        evaluations=tuple(evaluations),
        steps=steps,
    )


def _describe(
    inverter: Inverter,
    dc_ac_ratio: float,
    phase_ok: bool,
    dc_power_ok: bool,
    ratio_ok: bool,
    voc_ok: bool,
    mppt_ok: bool,
    current_ok: bool,
    configuration: StringConfiguration,
    min_ratio: float,
    max_ratio: float,
) -> str:
    """Monta a justificativa em português da aceitação ou rejeição do inversor."""
    problems: list[str] = []
    if not phase_ok:
        problems.append(f"inversor de {inverter.phases} fase(s) incompatível com a ligação")
    if not dc_power_ok:
        problems.append(f"potência CC acima do máximo de {fmt(inverter.max_dc_power_w, 0)} W")
    if not ratio_ok:
        problems.append(
            f"fator de sobredimensionamento {fmt(dc_ac_ratio)} fora da faixa "
            f"{fmt(min_ratio)}–{fmt(max_ratio)}"
        )
    if not voc_ok:
        problems.append(
            f"Voc a frio ({fmt(configuration.voc_cold_v, 1)} V) excede "
            f"{fmt(inverter.max_dc_voltage_v, 0)} V"
        )
    if not mppt_ok:
        problems.append(
            f"Vmp a quente ({fmt(configuration.vmp_hot_v, 1)} V) fora da faixa MPPT "
            f"{fmt(inverter.mppt_min_voltage_v, 0)}–{fmt(inverter.mppt_max_voltage_v, 0)} V"
        )
    if not current_ok:
        problems.append(
            f"corrente ({fmt(configuration.isc_per_mppt_a, 1)} A) excede "
            f"{fmt(inverter.max_input_current_a, 1)} A por MPPT"
        )
    if not problems:
        return (
            f"Compatível: {configuration.modules_in_series} módulo(s) em série × "
            f"{configuration.parallel_strings} string(s)"
        )
    return "Rejeitado: " + "; ".join(problems)
