"""Orquestração pura do algoritmo de dimensionamento (Figura 3 do TCC).

Recebe todas as entradas já resolvidas (irradiância, módulo, catálogo de
inversores e tarifa) e encadeia as etapas do cálculo, consolidando o memorial
completo. Não realiza nenhum acesso externo, o que permite verificar o
algoritmo de forma automatizada e independente da interface (RNF05).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from app.domain.consumption import ConsumptionAnalysis, analyze_consumption
from app.domain.entities import ConnectionType, Inverter, IrradianceData, PVModule, Tariff
from app.domain.financial import FinancialAnalysis, analyze_financials
from app.domain.generation import (
    DEFAULT_ANALYSIS_YEARS,
    DEFAULT_DEGRADATION_RATE,
    GenerationEstimate,
    estimate_generation,
)
from app.domain.inverter import InverterSelection, ThermalPremises, select_inverter
from app.domain.memorial import CalculationStep, fmt
from app.domain.sizing import ArraySizing, size_array

# Taxa de desempenho adotada no estudo de caso do TCC (faixa típica 0,70–0,80).
DEFAULT_PERFORMANCE_RATIO = 0.78
# Custo de referência por kWp instalado no mercado brasileiro (TCC, Seção 4.2).
DEFAULT_COST_PER_KWP_BRL = 4600.0
# Taxa mínima de atratividade adotada para o VPL.
DEFAULT_DISCOUNT_RATE = 0.10


@dataclass(frozen=True)
class SimulationPremises:
    """Premissas do cálculo, todas expostas ao usuário no memorial (RNF06)."""

    installation_year: int
    performance_ratio: float = DEFAULT_PERFORMANCE_RATIO
    degradation_rate: float = DEFAULT_DEGRADATION_RATE
    analysis_years: int = DEFAULT_ANALYSIS_YEARS
    cost_per_kwp_brl: float = DEFAULT_COST_PER_KWP_BRL
    discount_rate: float = DEFAULT_DISCOUNT_RATE
    apply_fio_b: bool = True
    min_ambient_temp_c: float = 0.0
    max_ambient_temp_c: float = 40.0
    min_dc_ac_ratio: float = 0.8
    max_dc_ac_ratio: float = 1.35


@dataclass(frozen=True)
class SimulationInput:
    """Conjunto completo de entradas do motor de cálculo."""

    monthly_consumption_kwh: Sequence[float]
    connection_type: ConnectionType
    available_area_m2: float
    irradiance: IrradianceData
    module: PVModule
    inverters: Sequence[Inverter]
    tariff: Tariff
    premises: SimulationPremises


@dataclass(frozen=True)
class SimulationResult:
    """Resultado consolidado, com o memorial completo e os avisos ao usuário."""

    consumption: ConsumptionAnalysis
    array: ArraySizing
    inverter: InverterSelection
    generation: GenerationEstimate
    financial: FinancialAnalysis
    steps: tuple[CalculationStep, ...]
    warnings: tuple[str, ...] = field(default_factory=tuple)


def run_simulation(data: SimulationInput) -> SimulationResult:
    """Executa o algoritmo de dimensionamento de ponta a ponta.

    Sequência (Figura 3): consumo faturável → HSP → potência e módulos →
    verificação de área → seleção do inversor → geração e retorno.
    """
    premises = data.premises
    warnings: list[str] = []

    consumption = analyze_consumption(data.monthly_consumption_kwh, data.connection_type)
    if consumption.excluded_month_indexes:
        months = ", ".join(str(i + 1) for i in consumption.excluded_month_indexes)
        warnings.append(
            f"{len(consumption.excluded_month_indexes)} mês(es) faturado(s) pelo custo de "
            f"disponibilidade ({consumption.availability_cost_kwh} kWh) foram desconsiderados "
            f"da média (posições: {months})."
        )

    hsp_step = CalculationStep(
        code="irradiance",
        description=(
            f"Horas de sol pleno médias anuais — fonte: {data.irradiance.source_description}"
        ),
        equation="HSP = média anual da irradiação diária no plano horizontal",
        reference="RF05",
        substitution="(" + " + ".join(fmt(v) for v in data.irradiance.monthly_hsp) + ") / 12",
        result=data.irradiance.annual_hsp,
        unit="kWh/m²·dia",
    )
    if data.irradiance.is_approximate:
        warnings.append(
            "Os dados de irradiância são aproximados (base local de contingência); "
            "o resultado deve ser revisado quando a base externa estiver disponível."
        )

    array = size_array(
        billable_consumption_kwh=consumption.billable_consumption_kwh,
        hsp=data.irradiance.annual_hsp,
        performance_ratio=premises.performance_ratio,
        module=data.module,
        available_area_m2=data.available_area_m2,
    )
    if array.area_limited:
        warnings.append(
            f"A área disponível ({fmt(array.available_area_m2)} m²) comporta apenas "
            f"{array.module_count} de {array.required_modules} módulos; o sistema compensa "
            f"cerca de {fmt(array.coverage_ratio * 100, 0)}% do consumo faturável."
        )

    inverter = select_inverter(
        module=data.module,
        module_count=array.module_count,
        inverters=data.inverters,
        connection_type=data.connection_type,
        thermal=ThermalPremises(
            min_ambient_temp_c=premises.min_ambient_temp_c,
            max_ambient_temp_c=premises.max_ambient_temp_c,
        ),
        min_dc_ac_ratio=premises.min_dc_ac_ratio,
        max_dc_ac_ratio=premises.max_dc_ac_ratio,
    )

    generation = estimate_generation(
        installed_power_kwp=array.installed_power_kwp,
        annual_hsp=data.irradiance.annual_hsp,
        monthly_hsp=data.irradiance.monthly_hsp,
        performance_ratio=premises.performance_ratio,
        degradation_rate=premises.degradation_rate,
        years=premises.analysis_years,
    )

    financial = analyze_financials(
        installed_power_kwp=array.installed_power_kwp,
        yearly_generation_kwh=generation.yearly_kwh,
        billable_consumption_kwh_month=consumption.billable_consumption_kwh,
        tariff=data.tariff,
        cost_per_kwp_brl=premises.cost_per_kwp_brl,
        discount_rate=premises.discount_rate,
        installation_year=premises.installation_year,
        apply_fio_b=premises.apply_fio_b,
    )
    if financial.first_year_surplus_kwh > 0:
        warnings.append(
            f"Excedente de {fmt(financial.first_year_surplus_kwh, 0)} kWh no primeiro ano "
            "permanece como crédito no sistema de compensação e não foi valorado."
        )
    if not premises.apply_fio_b:
        warnings.append(
            "A cobrança progressiva da parcela Fio B (Lei 14.300/2022) não foi aplicada; "
            "a economia apresentada é bruta."
        )

    steps = (
        *consumption.steps,
        hsp_step,
        *array.steps,
        *inverter.steps,
        *generation.steps,
        *financial.steps,
    )

    return SimulationResult(
        consumption=consumption,
        array=array,
        inverter=inverter,
        generation=generation,
        financial=financial,
        steps=steps,
        warnings=tuple(warnings),
    )
