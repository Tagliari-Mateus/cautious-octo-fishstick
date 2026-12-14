"""Estimativa de geração ao longo da vida útil (RF09).

Implementa a Equação 4 do TCC, que aplica a degradação progressiva dos
módulos, e a distribuição mensal do primeiro ano a partir das HSP mensais
(base da Figura 4 do TCC).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.errors import InvalidInputError
from app.domain.memorial import CalculationStep, fmt

DAYS_IN_MONTH: tuple[int, ...] = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
DAYS_IN_YEAR = 365

# Mediana da revisão de ~2 mil medições de Jordan e Kurtz (2013).
DEFAULT_DEGRADATION_RATE = 0.005
DEFAULT_ANALYSIS_YEARS = 25


@dataclass(frozen=True)
class GenerationEstimate:
    """Geração estimada do sistema.

    Attributes:
        first_year_kwh: geração no primeiro ano, Ea(1).
        yearly_kwh: geração ano a ano, Ea(1..N), considerando a degradação.
        monthly_first_year_kwh: geração mensal do primeiro ano (sem degradação).
        lifetime_kwh: soma da geração ao longo do horizonte analisado.
        degradation_rate: taxa anual de degradação adotada (d).
    """

    first_year_kwh: float
    yearly_kwh: tuple[float, ...]
    monthly_first_year_kwh: tuple[float, ...]
    lifetime_kwh: float
    degradation_rate: float
    steps: tuple[CalculationStep, ...]


def annual_generation(
    installed_power_kwp: float,
    annual_hsp: float,
    performance_ratio: float,
    degradation_rate: float,
    year: int,
) -> float:
    """Geração no ano ``year`` (Equação 4): Ea(n) = Pi × HSP × 365 × TD × (1 − d)^(n−1)."""
    if year < 1:
        raise InvalidInputError("O ano de análise deve ser maior ou igual a 1.")
    return (
        installed_power_kwp
        * annual_hsp
        * DAYS_IN_YEAR
        * performance_ratio
        * (1 - degradation_rate) ** (year - 1)
    )


def monthly_generation(
    installed_power_kwp: float, monthly_hsp: Sequence[float], performance_ratio: float
) -> tuple[float, ...]:
    """Geração mensal do primeiro ano: E_m = Pi × HSP_m × dias_m × TD."""
    if len(monthly_hsp) != 12:
        raise InvalidInputError("São necessárias 12 HSP mensais.")
    return tuple(
        installed_power_kwp * hsp * days * performance_ratio
        for hsp, days in zip(monthly_hsp, DAYS_IN_MONTH, strict=True)
    )


def estimate_generation(
    installed_power_kwp: float,
    annual_hsp: float,
    monthly_hsp: Sequence[float],
    performance_ratio: float,
    degradation_rate: float = DEFAULT_DEGRADATION_RATE,
    years: int = DEFAULT_ANALYSIS_YEARS,
) -> GenerationEstimate:
    """Estima a geração anual ao longo de ``years`` anos e a mensal do primeiro ano."""
    if not 0 <= degradation_rate < 1:
        raise InvalidInputError("A taxa de degradação deve estar entre 0 e 1.")
    if years < 1:
        raise InvalidInputError("O horizonte de análise deve ter ao menos um ano.")

    yearly = tuple(
        annual_generation(installed_power_kwp, annual_hsp, performance_ratio, degradation_rate, n)
        for n in range(1, years + 1)
    )
    monthly = monthly_generation(installed_power_kwp, monthly_hsp, performance_ratio)

    steps = (
        CalculationStep(
            code="first_year_generation",
            description="Geração estimada no primeiro ano",
            equation="Ea(1) = Pi × HSP × 365 × TD",
            reference="Eq. 4",
            substitution=(
                f"{fmt(installed_power_kwp)} × {fmt(annual_hsp)} × 365 × {fmt(performance_ratio)}"
            ),
            result=yearly[0],
            unit="kWh",
        ),
        CalculationStep(
            code="last_year_generation",
            description=f"Geração estimada no ano {years}, considerando a degradação dos módulos",
            equation="Ea(n) = Ea(1) × (1 − d)^(n−1)",
            reference="Eq. 4 (JORDAN; KURTZ, 2013)",
            substitution=f"{fmt(yearly[0])} × (1 − {fmt(degradation_rate, 3)})^{years - 1}",
            result=yearly[-1],
            unit="kWh",
        ),
    )

    return GenerationEstimate(
        first_year_kwh=yearly[0],
        yearly_kwh=yearly,
        monthly_first_year_kwh=monthly,
        lifetime_kwh=sum(yearly),
        degradation_rate=degradation_rate,
        steps=steps,
    )
