"""Esquemas de entrada e saída da API (validação e documentação OpenAPI).

Os nomes dos campos são em inglês; as descrições, em português, alimentam a
documentação automática consumida pela interface web.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.entities import ConnectionType, IrradianceSource
from app.domain.simulation import (
    DEFAULT_COST_PER_KWP_BRL,
    DEFAULT_DISCOUNT_RATE,
    DEFAULT_PERFORMANCE_RATIO,
)
from app.services.simulation_service import SimulationOutcome

# --------------------------------------------------------------------------- #
# Entrada
# --------------------------------------------------------------------------- #


class LocationIn(BaseModel):
    latitude: float = Field(ge=-90, le=90, description="Latitude em graus decimais.")
    longitude: float = Field(ge=-180, le=180, description="Longitude em graus decimais.")


class TariffOverrideIn(BaseModel):
    energy_tariff_brl_kwh: float = Field(gt=0, description="Tarifa total com impostos (R$/kWh).")
    tusd_fio_b_brl_kwh: float = Field(ge=0, description="Parcela TUSD Fio B (R$/kWh).")


class PremisesIn(BaseModel):
    """Premissas ajustáveis. Todos os valores são ecoados na resposta e no memorial."""

    installation_year: int | None = Field(
        default=None,
        ge=2000,
        le=2100,
        description="Ano civil de instalação; padrão: ano corrente. Define a escala do Fio B.",
    )
    performance_ratio: float = Field(
        default=DEFAULT_PERFORMANCE_RATIO, gt=0, le=1, description="Taxa de desempenho (TD)."
    )
    degradation_rate: float = Field(
        default=0.005, ge=0, lt=1, description="Degradação anual dos módulos (fração)."
    )
    analysis_years: int = Field(default=25, ge=1, le=40, description="Horizonte de análise.")
    cost_per_kwp_brl: float = Field(
        default=DEFAULT_COST_PER_KWP_BRL, gt=0, description="Custo por kWp instalado (R$)."
    )
    discount_rate: float = Field(
        default=DEFAULT_DISCOUNT_RATE, ge=0, le=1, description="Taxa de desconto anual para o VPL."
    )
    apply_fio_b: bool = Field(default=True, description="Aplicar a cobrança progressiva do Fio B.")
    min_ambient_temp_c: float = Field(default=0.0, ge=-30, le=30)
    max_ambient_temp_c: float = Field(default=40.0, ge=10, le=60)
    min_dc_ac_ratio: float = Field(default=0.8, gt=0, le=2)
    max_dc_ac_ratio: float = Field(default=1.35, gt=0, le=2)

    @model_validator(mode="after")
    def _check_ranges(self) -> PremisesIn:
        if self.min_dc_ac_ratio > self.max_dc_ac_ratio:
            raise ValueError("min_dc_ac_ratio não pode ser maior que max_dc_ac_ratio")
        if self.min_ambient_temp_c > self.max_ambient_temp_c:
            raise ValueError("min_ambient_temp_c não pode ser maior que max_ambient_temp_c")
        return self


class SimulationRequest(BaseModel):
    monthly_consumption_kwh: list[float] = Field(
        min_length=1,
        max_length=24,
        description="Histórico de consumo mensal em kWh (recomendados 12 meses).",
    )
    connection_type: ConnectionType = Field(description="Tipo de ligação da unidade consumidora.")
    location: LocationIn
    available_area_m2: float = Field(gt=0, description="Área útil disponível para os módulos (m²).")
    module_id: str | None = Field(
        default=None, description="Módulo do catálogo; padrão configurado."
    )
    tariff_id: str | None = Field(
        default=None, description="Tarifa do catálogo; padrão configurado."
    )
    tariff_override: TariffOverrideIn | None = Field(
        default=None, description="Componentes tarifárias informadas pelo usuário (prevalecem)."
    )
    premises: PremisesIn = Field(default_factory=PremisesIn)

    @model_validator(mode="after")
    def _check_consumption(self) -> SimulationRequest:
        if any(v < 0 for v in self.monthly_consumption_kwh):
            raise ValueError("o consumo mensal não pode ser negativo")
        return self


# --------------------------------------------------------------------------- #
# Saída
# --------------------------------------------------------------------------- #


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True, ser_json_inf_nan="null")


class CalculationStepOut(_Out):
    code: str
    description: str
    equation: str
    reference: str
    substitution: str
    result: float
    unit: str


class ConsumptionOut(_Out):
    monthly_consumption_kwh: list[float]
    availability_cost_kwh: int
    excluded_month_indexes: list[int]
    considered_months: int
    average_consumption_kwh: float
    billable_consumption_kwh: float


class IrradianceOut(_Out):
    latitude: float
    longitude: float
    monthly_hsp: list[float]
    annual_hsp: float
    source: IrradianceSource
    source_description: str
    is_approximate: bool
    from_cache: bool = False


class PVModuleOut(_Out):
    id: str
    manufacturer: str
    model: str
    power_wp: float
    voc_v: float
    vmp_v: float
    isc_a: float
    imp_a: float
    temp_coeff_voc_pct_per_c: float
    temp_coeff_pmax_pct_per_c: float
    noct_c: float
    area_m2: float


class InverterOut(_Out):
    id: str
    manufacturer: str
    model: str
    nominal_ac_power_w: float
    max_dc_power_w: float
    max_dc_voltage_v: float
    mppt_min_voltage_v: float
    mppt_max_voltage_v: float
    max_input_current_a: float
    mppt_count: int
    phases: int


class TariffOut(_Out):
    id: str
    distributor: str
    state: str
    subgroup: str
    energy_tariff_brl_kwh: float
    tusd_fio_b_brl_kwh: float
    reference_date: date
    source: str


class PremisesOut(_Out):
    installation_year: int
    performance_ratio: float
    degradation_rate: float
    analysis_years: int
    cost_per_kwp_brl: float
    discount_rate: float
    apply_fio_b: bool
    min_ambient_temp_c: float
    max_ambient_temp_c: float
    min_dc_ac_ratio: float
    max_dc_ac_ratio: float


class ArrayOut(_Out):
    peak_power_kwp: float
    required_modules: int
    module_count: int
    installed_power_kwp: float
    occupied_area_m2: float
    available_area_m2: float
    area_limited: bool
    coverage_ratio: float


class StringConfigurationOut(_Out):
    modules_in_series: int
    parallel_strings: int
    voc_cold_v: float
    vmp_hot_v: float
    isc_per_mppt_a: float


class CompatibilityCheckOut(_Out):
    inverter_id: str
    inverter_name: str
    nominal_ac_power_w: float
    dc_ac_ratio: float
    configuration: StringConfigurationOut
    phase_ok: bool
    dc_power_ok: bool
    ratio_ok: bool
    voc_ok: bool
    mppt_ok: bool
    current_ok: bool
    compatible: bool
    reason: str


class InverterSelectionOut(_Out):
    inverter: InverterOut
    configuration: StringConfigurationOut
    dc_ac_ratio: float
    max_cell_temperature_c: float
    evaluations: list[CompatibilityCheckOut]


class GenerationOut(_Out):
    first_year_kwh: float
    yearly_kwh: list[float]
    monthly_first_year_kwh: list[float]
    lifetime_kwh: float
    degradation_rate: float


class CashFlowOut(_Out):
    year_index: int
    calendar_year: int
    generation_kwh: float
    compensated_kwh: float
    surplus_kwh: float
    gross_savings_brl: float
    fio_b_share: float
    fio_b_charge_brl: float
    net_savings_brl: float
    cumulative_net_brl: float


class FinancialOut(_Out):
    investment_brl: float
    cost_per_kwp_brl: float
    annual_billable_kwh: float
    first_year_compensated_kwh: float
    first_year_surplus_kwh: float
    first_year_gross_savings_brl: float
    first_year_net_savings_brl: float
    simple_payback_years: float
    net_payback_years: float | None
    npv_brl: float
    irr: float | None
    discount_rate: float
    apply_fio_b: bool
    cash_flows: list[CashFlowOut]


class SimulationResponse(_Out):
    connection_type: ConnectionType
    connection_type_label: str
    consumption: ConsumptionOut
    irradiance: IrradianceOut
    module: PVModuleOut
    tariff: TariffOut
    premises: PremisesOut
    array: ArrayOut
    inverter: InverterSelectionOut
    generation: GenerationOut
    financial: FinancialOut
    memorial: list[CalculationStepOut] = Field(description="Todas as etapas do cálculo (RNF06).")
    warnings: list[str]
    elapsed_ms: float

    @classmethod
    def from_outcome(cls, outcome: SimulationOutcome) -> SimulationResponse:
        result = outcome.result
        return cls(
            connection_type=outcome.command.connection_type,
            connection_type_label=outcome.command.connection_type.label_pt_br,
            consumption=ConsumptionOut.model_validate(result.consumption),
            irradiance=IrradianceOut.model_validate(
                {
                    **IrradianceOut.model_validate(outcome.irradiance).model_dump(),
                    "from_cache": outcome.irradiance_from_cache,
                }
            ),
            module=PVModuleOut.model_validate(outcome.module),
            tariff=TariffOut.model_validate(outcome.tariff),
            premises=PremisesOut.model_validate(outcome.premises),
            array=ArrayOut.model_validate(result.array),
            inverter=InverterSelectionOut.model_validate(result.inverter),
            generation=GenerationOut.model_validate(result.generation),
            financial=FinancialOut.model_validate(result.financial),
            memorial=[CalculationStepOut.model_validate(step) for step in result.steps],
            warnings=list(outcome.warnings),
            elapsed_ms=round(outcome.elapsed_ms, 2),
        )


class ConnectionTypeOut(BaseModel):
    value: ConnectionType
    label: str
    availability_cost_kwh: int


class ErrorResponse(BaseModel):
    detail: str
    code: str = "error"
    details: dict = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str
