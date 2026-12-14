"""Indicadores de retorno do investimento (RF10).

Implementa a Equação 5 do TCC (tempo de retorno simples) e, complementarmente,
o valor presente líquido (VPL) e a taxa interna de retorno (TIR) do fluxo de
caixa, considerando as regras de compensação da Lei nº 14.300/2022.

Premissas adotadas:

* a economia é calculada sobre a energia efetivamente compensada, limitada ao
  consumo faturável anual; o excedente permanece como crédito e não é
  valorado;
* toda a energia compensada é tratada como injetada na rede, hipótese
  conservadora para a cobrança da parcela TUSD Fio B;
* não são considerados custos de operação e manutenção, troca de inversor nem
  reajuste tarifário — limitações registradas no TCC.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.entities import Tariff
from app.domain.errors import InvalidInputError
from app.domain.memorial import CalculationStep, fmt

# Percentual da TUSD Fio B cobrado sobre a energia compensada, por ano civil,
# para unidades que solicitaram acesso após 7 de janeiro de 2023
# (Lei nº 14.300/2022, art. 27).
FIO_B_SCHEDULE: dict[int, float] = {
    2023: 0.15,
    2024: 0.30,
    2025: 0.45,
    2026: 0.60,
    2027: 0.75,
    2028: 0.90,
}
FIO_B_FULL_SHARE_FROM_YEAR = 2029


def fio_b_share(calendar_year: int) -> float:
    """Fração da TUSD Fio B cobrada no ano civil informado (Lei 14.300/2022)."""
    if calendar_year < min(FIO_B_SCHEDULE):
        return 0.0
    if calendar_year >= FIO_B_FULL_SHARE_FROM_YEAR:
        return 1.0
    return FIO_B_SCHEDULE[calendar_year]


@dataclass(frozen=True)
class YearlyCashFlow:
    """Fluxo de caixa de um ano da análise."""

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


@dataclass(frozen=True)
class FinancialAnalysis:
    """Indicadores econômicos do sistema proposto.

    Attributes:
        simple_payback_years: tempo de retorno pela Equação 5, sobre a economia bruta
            do primeiro ano — valor comparável ao apresentado no TCC.
        net_payback_years: ano em que o fluxo de caixa líquido acumulado cobre o
            investimento (interpolado); ``None`` se não ocorrer no horizonte.
        npv_brl: valor presente líquido à taxa de desconto informada.
        irr: taxa interna de retorno (fração ao ano); ``None`` se indeterminada.
    """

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
    cash_flows: tuple[YearlyCashFlow, ...]
    steps: tuple[CalculationStep, ...]


def net_present_value(rate: float, investment: float, flows: Sequence[float]) -> float:
    """VPL = −Ci + Σ F_n / (1 + r)^n."""
    return -investment + sum(flow / (1 + rate) ** n for n, flow in enumerate(flows, start=1))


def internal_rate_of_return(
    investment: float, flows: Sequence[float], lower: float = -0.99, upper: float = 10.0
) -> float | None:
    """TIR por bissecção (método determinístico, sem dependências externas).

    Retorna ``None`` quando o VPL não muda de sinal no intervalo pesquisado.
    """
    f_lower = net_present_value(lower, investment, flows)
    f_upper = net_present_value(upper, investment, flows)
    if f_lower * f_upper > 0:
        return None
    for _ in range(200):
        mid = (lower + upper) / 2
        f_mid = net_present_value(mid, investment, flows)
        if abs(f_mid) < 1e-6:
            return mid
        if f_lower * f_mid < 0:
            upper = mid
        else:
            lower, f_lower = mid, f_mid
    return (lower + upper) / 2


def analyze_financials(
    installed_power_kwp: float,
    yearly_generation_kwh: Sequence[float],
    billable_consumption_kwh_month: float,
    tariff: Tariff,
    cost_per_kwp_brl: float,
    discount_rate: float,
    installation_year: int,
    apply_fio_b: bool = True,
) -> FinancialAnalysis:
    """Calcula investimento, economia anual, tempo de retorno, VPL e TIR."""
    if cost_per_kwp_brl <= 0:
        raise InvalidInputError("O custo por kWp instalado deve ser positivo.")
    if discount_rate < 0:
        raise InvalidInputError("A taxa de desconto não pode ser negativa.")
    if not yearly_generation_kwh:
        raise InvalidInputError("É necessária ao menos uma estimativa anual de geração.")

    investment = installed_power_kwp * cost_per_kwp_brl
    annual_billable = billable_consumption_kwh_month * 12

    cash_flows: list[YearlyCashFlow] = []
    cumulative = -investment
    for index, generation in enumerate(yearly_generation_kwh, start=1):
        calendar_year = installation_year + index - 1
        compensated = min(generation, annual_billable)
        surplus = max(generation - annual_billable, 0.0)
        gross = compensated * tariff.energy_tariff_brl_kwh
        share = fio_b_share(calendar_year) if apply_fio_b else 0.0
        fio_b_charge = compensated * share * tariff.tusd_fio_b_brl_kwh
        net = gross - fio_b_charge
        cumulative += net
        cash_flows.append(
            YearlyCashFlow(
                year_index=index,
                calendar_year=calendar_year,
                generation_kwh=generation,
                compensated_kwh=compensated,
                surplus_kwh=surplus,
                gross_savings_brl=gross,
                fio_b_share=share,
                fio_b_charge_brl=fio_b_charge,
                net_savings_brl=net,
                cumulative_net_brl=cumulative,
            )
        )

    first = cash_flows[0]
    simple_payback = (
        investment / first.gross_savings_brl if first.gross_savings_brl > 0 else float("inf")
    )
    net_flows = [cf.net_savings_brl for cf in cash_flows]
    npv = net_present_value(discount_rate, investment, net_flows)
    irr = internal_rate_of_return(investment, net_flows)
    net_payback = _cumulative_payback(investment, net_flows)

    steps: list[CalculationStep] = [
        CalculationStep(
            code="investment",
            description="Investimento estimado",
            equation="Ci = Pi × custo por kWp",
            substitution=f"{fmt(installed_power_kwp)} kWp × R$ {fmt(cost_per_kwp_brl)}",
            result=investment,
            unit="R$",
        ),
        CalculationStep(
            code="compensated_energy",
            description="Energia compensada no primeiro ano (limitada ao consumo faturável anual)",
            equation="Ec = mín(Ea(1); Ef × 12)",
            reference="Lei 14.300/2022 (SCEE)",
            substitution=(
                f"mín({fmt(first.generation_kwh)}; {fmt(billable_consumption_kwh_month)} × 12)"
            ),
            result=first.compensated_kwh,
            unit="kWh",
        ),
        CalculationStep(
            code="gross_savings",
            description="Economia anual bruta no primeiro ano",
            equation="Sa = Ec × tarifa",
            substitution=(
                f"{fmt(first.compensated_kwh)} × R$ {fmt(tariff.energy_tariff_brl_kwh, 4)}"
            ),
            result=first.gross_savings_brl,
            unit="R$/ano",
        ),
    ]
    if apply_fio_b:
        steps.append(
            CalculationStep(
                code="fio_b_charge",
                description=(
                    f"Parcela TUSD Fio B cobrada em {first.calendar_year} "
                    f"({fmt(first.fio_b_share * 100, 0)}% conforme a Lei 14.300/2022)"
                ),
                equation="Cfb = Ec × p(ano) × TUSD Fio B",
                reference="Lei 14.300/2022, art. 27",
                substitution=(
                    f"{fmt(first.compensated_kwh)} × {fmt(first.fio_b_share)} × "
                    f"R$ {fmt(tariff.tusd_fio_b_brl_kwh, 4)}"
                ),
                result=first.fio_b_charge_brl,
                unit="R$/ano",
            )
        )
    steps.extend(
        [
            CalculationStep(
                code="simple_payback",
                description="Tempo de retorno simples (sobre a economia bruta)",
                equation="Tr = Ci / Sa",
                reference="Eq. 5",
                substitution=f"{fmt(investment)} / {fmt(first.gross_savings_brl)}",
                result=simple_payback,
                unit="anos",
            ),
            CalculationStep(
                code="npv",
                description=f"Valor presente líquido à taxa de {fmt(discount_rate * 100, 1)}% a.a.",
                equation="VPL = −Ci + Σ Fn / (1 + r)^n",
                substitution=(
                    f"−{fmt(investment)} + Σ Fn / (1 + {fmt(discount_rate, 3)})^n, "
                    f"n = 1..{len(cash_flows)}"
                ),
                result=npv,
                unit="R$",
            ),
        ]
    )
    if irr is not None:
        steps.append(
            CalculationStep(
                code="irr",
                description="Taxa interna de retorno do fluxo de caixa líquido",
                equation="Σ Fn / (1 + TIR)^n = Ci",
                substitution=f"raiz do VPL para n = 1..{len(cash_flows)}",
                result=irr * 100,
                unit="% a.a.",
            )
        )

    return FinancialAnalysis(
        investment_brl=investment,
        cost_per_kwp_brl=cost_per_kwp_brl,
        annual_billable_kwh=annual_billable,
        first_year_compensated_kwh=first.compensated_kwh,
        first_year_surplus_kwh=first.surplus_kwh,
        first_year_gross_savings_brl=first.gross_savings_brl,
        first_year_net_savings_brl=first.net_savings_brl,
        simple_payback_years=simple_payback,
        net_payback_years=net_payback,
        npv_brl=npv,
        irr=irr,
        discount_rate=discount_rate,
        apply_fio_b=apply_fio_b,
        cash_flows=tuple(cash_flows),
        steps=tuple(steps),
    )


def _cumulative_payback(investment: float, flows: Sequence[float]) -> float | None:
    """Ano (fracionário) em que o fluxo acumulado iguala o investimento."""
    cumulative = 0.0
    for index, flow in enumerate(flows, start=1):
        previous = cumulative
        cumulative += flow
        if cumulative >= investment:
            if flow <= 0:
                return float(index)
            return (index - 1) + (investment - previous) / flow
    return None
