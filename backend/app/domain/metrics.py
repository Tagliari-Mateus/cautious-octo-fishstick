"""Métricas do protocolo de validação (Seção 3.5 do TCC)."""

from __future__ import annotations

from collections.abc import Sequence

from app.domain.errors import InvalidInputError


def mape(reference: Sequence[float], calculated: Sequence[float]) -> float:
    """Erro percentual absoluto médio (Equação 6): MAPE = (100/m) × Σ |(Vr − Vc) / Vr|.

    Args:
        reference: valores observados nos projetos instalados (Vr).
        calculated: valores produzidos pelo algoritmo (Vc), na mesma ordem.

    Raises:
        InvalidInputError: séries vazias, de tamanhos diferentes ou com referência nula.
    """
    if not reference or len(reference) != len(calculated):
        raise InvalidInputError("As séries de referência e calculada devem ter o mesmo tamanho.")
    if any(v == 0 for v in reference):
        raise InvalidInputError("Valores de referência nulos inviabilizam o cálculo do MAPE.")
    total = sum(abs((vr - vc) / vr) for vr, vc in zip(reference, calculated, strict=True))
    return 100 * total / len(reference)
