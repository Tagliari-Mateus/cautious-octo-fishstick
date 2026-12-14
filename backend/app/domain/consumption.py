"""Tratamento do histórico de consumo (RF03 e RF04).

Meses faturados pelo custo de disponibilidade não representam consumo efetivo
e, se considerados, distorcem a média para baixo, provocando
subdimensionamento. Por isso são identificados e excluídos antes do cálculo do
consumo faturável (Equação 1 do TCC).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.entities import ConnectionType
from app.domain.errors import InsufficientConsumptionDataError, InvalidInputError
from app.domain.memorial import CalculationStep, fmt


@dataclass(frozen=True)
class ConsumptionAnalysis:
    """Resultado do tratamento do histórico de consumo.

    Attributes:
        monthly_consumption_kwh: histórico informado, na ordem recebida.
        availability_cost_kwh: custo de disponibilidade (Ed) aplicado.
        excluded_month_indexes: posições (base 0) dos meses faturados pelo mínimo.
        considered_months: quantidade de meses utilizados na média.
        average_consumption_kwh: consumo médio mensal (Em).
        billable_consumption_kwh: consumo faturável (Ef = Em − Ed).
        steps: etapas do memorial produzidas nesta fase.
    """

    monthly_consumption_kwh: tuple[float, ...]
    availability_cost_kwh: int
    excluded_month_indexes: tuple[int, ...]
    considered_months: int
    average_consumption_kwh: float
    billable_consumption_kwh: float
    steps: tuple[CalculationStep, ...]


def is_billed_at_minimum(consumption_kwh: float, availability_cost_kwh: int) -> bool:
    """Indica se o mês foi faturado pelo custo de disponibilidade (RF03).

    Considera-se faturado pelo mínimo o mês cujo consumo registrado é menor ou
    igual ao custo de disponibilidade da ligação.
    """
    return consumption_kwh <= availability_cost_kwh


def analyze_consumption(
    monthly_consumption_kwh: Sequence[float],
    connection_type: ConnectionType,
) -> ConsumptionAnalysis:
    """Calcula o consumo médio e o consumo faturável da unidade consumidora.

    Args:
        monthly_consumption_kwh: histórico de consumo mensal em kWh (idealmente 12 meses).
        connection_type: tipo de ligação, que define o custo de disponibilidade.

    Raises:
        InvalidInputError: histórico vazio ou com valores negativos.
        InsufficientConsumptionDataError: todos os meses faturados pelo mínimo.
    """
    values = tuple(float(v) for v in monthly_consumption_kwh)
    if not values:
        raise InvalidInputError("Informe ao menos um mês de consumo.")
    if any(v < 0 for v in values):
        raise InvalidInputError("O consumo mensal não pode ser negativo.")

    availability_cost = connection_type.availability_cost_kwh

    excluded = tuple(
        index
        for index, value in enumerate(values)
        if is_billed_at_minimum(value, availability_cost)
    )
    considered = [value for index, value in enumerate(values) if index not in excluded]
    if not considered:
        raise InsufficientConsumptionDataError(
            "Todos os meses informados foram faturados pelo custo de disponibilidade "
            f"({availability_cost} kWh). Não há consumo efetivo para dimensionar o sistema.",
            details={"availability_cost_kwh": availability_cost},
        )

    average = sum(considered) / len(considered)
    billable = average - availability_cost

    steps = (
        CalculationStep(
            code="average_consumption",
            description=(
                "Consumo médio mensal, desconsiderando os meses faturados pelo custo de "
                f"disponibilidade ({len(excluded)} de {len(values)} meses excluídos)"
            ),
            equation="Em = Σ Ei / n",
            reference="RF03",
            substitution=f"({' + '.join(fmt(v) for v in considered)}) / {len(considered)}",
            result=average,
            unit="kWh/mês",
        ),
        CalculationStep(
            code="billable_consumption",
            description="Consumo faturável, descontado o custo de disponibilidade",
            equation="Ef = Em − Ed",
            reference="Eq. 1 (REN ANEEL 1.000/2021, art. 291)",
            substitution=f"{fmt(average)} − {availability_cost}",
            result=billable,
            unit="kWh/mês",
        ),
    )

    return ConsumptionAnalysis(
        monthly_consumption_kwh=values,
        availability_cost_kwh=availability_cost,
        excluded_month_indexes=excluded,
        considered_months=len(considered),
        average_consumption_kwh=average,
        billable_consumption_kwh=billable,
        steps=steps,
    )
