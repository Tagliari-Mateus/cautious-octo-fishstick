"""Entidades do domínio de pré-dimensionamento fotovoltaico.

Todas as estruturas são imutáveis (``frozen=True``) para que o motor de cálculo
opere como um conjunto de funções puras (RNF02 e RNF05).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum


class ConnectionType(StrEnum):
    """Tipo de ligação da unidade consumidora do grupo B.

    O custo de disponibilidade associado a cada tipo segue o art. 291 da
    Resolução Normativa ANEEL nº 1.000/2021.
    """

    SINGLE_PHASE = "single_phase"
    TWO_PHASE_TWO_WIRES = "two_phase_two_wires"
    TWO_PHASE_THREE_WIRES = "two_phase_three_wires"
    THREE_PHASE = "three_phase"

    @property
    def availability_cost_kwh(self) -> int:
        """Custo de disponibilidade (Ed) em kWh/mês, conforme REN 1.000/2021, art. 291."""
        return _AVAILABILITY_COST_KWH[self]

    @property
    def label_pt_br(self) -> str:
        """Descrição em português para exibição ao usuário e no memorial."""
        return _CONNECTION_LABELS[self]

    def accepts_inverter_phases(self, phases: int) -> bool:
        """Indica se um inversor com ``phases`` fases pode ser ligado nesta unidade.

        Ligações monofásicas e bifásicas recebem inversores monofásicos; ligações
        trifásicas aceitam inversores monofásicos ou trifásicos.
        """
        if self is ConnectionType.THREE_PHASE:
            return phases in (1, 3)
        return phases == 1


_AVAILABILITY_COST_KWH: dict[ConnectionType, int] = {
    ConnectionType.SINGLE_PHASE: 30,
    ConnectionType.TWO_PHASE_TWO_WIRES: 30,
    ConnectionType.TWO_PHASE_THREE_WIRES: 50,
    ConnectionType.THREE_PHASE: 100,
}

_CONNECTION_LABELS: dict[ConnectionType, str] = {
    ConnectionType.SINGLE_PHASE: "Monofásica",
    ConnectionType.TWO_PHASE_TWO_WIRES: "Bifásica a dois condutores",
    ConnectionType.TWO_PHASE_THREE_WIRES: "Bifásica a três condutores",
    ConnectionType.THREE_PHASE: "Trifásica",
}


@dataclass(frozen=True)
class PVModule:
    """Módulo fotovoltaico com os parâmetros elétricos em STC.

    Os coeficientes de temperatura são expressos em %/°C (valores negativos).
    Na ausência de coeficiente específico de Vmp, adota-se o coeficiente de
    Pmax como aproximação conservadora (PINHO; GALDINO, 2014).
    """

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

    @property
    def display_name(self) -> str:
        return f"{self.manufacturer} {self.model} ({self.power_wp:.0f} Wp)"


@dataclass(frozen=True)
class Inverter:
    """Inversor conectado à rede com os limites de entrada CC usados na verificação (RF08)."""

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

    @property
    def display_name(self) -> str:
        return f"{self.manufacturer} {self.model} ({self.nominal_ac_power_w / 1000:.1f} kW)"


@dataclass(frozen=True)
class Tariff:
    """Componentes tarifárias utilizadas no cálculo da economia (RF10).

    Attributes:
        energy_tariff_brl_kwh: tarifa total paga pelo consumidor, com impostos, em R$/kWh.
        tusd_fio_b_brl_kwh: parcela TUSD Fio B, em R$/kWh, sobre a qual incide a cobrança
            progressiva da Lei nº 14.300/2022.
    """

    id: str
    distributor: str
    state: str
    subgroup: str
    energy_tariff_brl_kwh: float
    tusd_fio_b_brl_kwh: float
    reference_date: date
    source: str = ""


class IrradianceSource(StrEnum):
    """Origem dos dados de irradiância, sempre informada ao usuário."""

    NASA_POWER = "nasa_power"
    LOCAL_ATLAS = "local_atlas"
    USER_PROVIDED = "user_provided"


@dataclass(frozen=True)
class IrradianceData:
    """Horas de sol pleno (HSP) mensais e anual para uma coordenada.

    Os valores são expressos em kWh/m²·dia no plano horizontal.
    """

    latitude: float
    longitude: float
    monthly_hsp: tuple[float, ...]
    annual_hsp: float
    source: IrradianceSource
    source_description: str
    is_approximate: bool = False

    def __post_init__(self) -> None:
        if len(self.monthly_hsp) != 12:
            raise ValueError("monthly_hsp deve conter exatamente 12 valores")
