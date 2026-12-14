"""Estruturas do memorial de cálculo.

Cada etapa relevante do algoritmo registra a equação utilizada, a substituição
numérica e o resultado, de modo que todas as premissas fiquem rastreáveis
(RNF06). O memorial é a principal característica que diferencia a plataforma
das ferramentas gratuitas analisadas no TCC.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CalculationStep:
    """Uma etapa do memorial de cálculo.

    Attributes:
        code: identificador estável da etapa (útil para testes e para a interface).
        description: descrição em português do que a etapa calcula.
        substitution: expressão com os valores numéricos substituídos, ex. ``"265,83 − 50"``.
        result: valor numérico resultante.
        unit: unidade do resultado, ex. ``"kWh/mês"``.
        equation: forma simbólica da equação, ex. ``"Ef = Em − Ed"``.
        reference: referência à equação no TCC (``"Eq. 1"``) ou à norma aplicável.
    """

    code: str
    description: str
    substitution: str
    result: float
    unit: str
    equation: str = ""
    reference: str = ""


def fmt(value: float, decimals: int = 2) -> str:
    """Formata um número no padrão brasileiro (vírgula decimal, ponto de milhar).

    >>> fmt(10764)
    '10.764,00'
    >>> fmt(2.3175, 3)
    '2,318'
    """
    text = f"{value:,.{decimals}f}"
    # Troca separadores: "10,764.00" -> "10.764,00"
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def fmt_int(value: float) -> str:
    """Formata um inteiro com separador de milhar no padrão brasileiro."""
    return fmt(value, 0)
