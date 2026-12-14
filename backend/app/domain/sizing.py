"""Dimensionamento do arranjo fotovoltaico (RF06 e RF07).

Implementa as Equações 2 e 3 do TCC e a verificação da área útil disponível,
primeiro ponto de decisão do fluxograma do algoritmo (Figura 3).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.domain.entities import PVModule
from app.domain.errors import InsufficientAreaError, InvalidInputError
from app.domain.memorial import CalculationStep, fmt

# Tolerância para evitar que ruído de ponto flutuante eleve o arredondamento
# (ex.: 4,0000000001 → 5 módulos).
_EPSILON = 1e-9


@dataclass(frozen=True)
class ArraySizing:
    """Configuração do arranjo resultante do dimensionamento.

    Attributes:
        peak_power_kwp: potência de pico requerida (Pp), Equação 2.
        required_modules: quantidade de módulos necessária (N), Equação 3.
        module_count: quantidade adotada após a verificação de área.
        installed_power_kwp: potência instalada (Pi = N × Pmod).
        occupied_area_m2: área ocupada pelo arranjo.
        available_area_m2: área útil informada pelo usuário.
        area_limited: ``True`` quando a área reduziu o arranjo.
        coverage_ratio: razão Pi / Pp; abaixo de 1 indica compensação parcial.
    """

    peak_power_kwp: float
    required_modules: int
    module_count: int
    installed_power_kwp: float
    occupied_area_m2: float
    available_area_m2: float
    area_limited: bool
    coverage_ratio: float
    steps: tuple[CalculationStep, ...]


def calculate_peak_power(
    billable_consumption_kwh: float, hsp: float, performance_ratio: float
) -> float:
    """Potência de pico em kWp (Equação 2): Pp = Ef / (30 × HSP × TD)."""
    if hsp <= 0:
        raise InvalidInputError("As horas de sol pleno (HSP) devem ser positivas.")
    if not 0 < performance_ratio <= 1:
        raise InvalidInputError("A taxa de desempenho deve estar entre 0 e 1.")
    if billable_consumption_kwh <= 0:
        raise InvalidInputError("O consumo faturável deve ser positivo.")
    return billable_consumption_kwh / (30 * hsp * performance_ratio)


def calculate_module_count(peak_power_kwp: float, module_power_wp: float) -> int:
    """Quantidade de módulos (Equação 3): N = ⌈Pp / Pmod⌉."""
    if module_power_wp <= 0:
        raise InvalidInputError("A potência do módulo deve ser positiva.")
    return math.ceil(peak_power_kwp * 1000 / module_power_wp - _EPSILON)


def size_array(
    billable_consumption_kwh: float,
    hsp: float,
    performance_ratio: float,
    module: PVModule,
    available_area_m2: float,
) -> ArraySizing:
    """Dimensiona o arranjo e o confronta com a área útil disponível.

    Quando a área não comporta a quantidade necessária, o arranjo é ajustado ao
    limite físico do local e o cálculo prossegue com a configuração reduzida,
    situação em que o sistema deixa de compensar a totalidade do consumo
    faturável (ver Figura 3 do TCC).

    Raises:
        InsufficientAreaError: a área não comporta sequer um módulo.
    """
    if available_area_m2 <= 0:
        raise InvalidInputError("A área útil disponível deve ser positiva.")

    peak_power_kwp = calculate_peak_power(billable_consumption_kwh, hsp, performance_ratio)
    required_modules = calculate_module_count(peak_power_kwp, module.power_wp)

    max_modules_by_area = math.floor(available_area_m2 / module.area_m2 + _EPSILON)
    if max_modules_by_area < 1:
        raise InsufficientAreaError(
            f"A área disponível ({fmt(available_area_m2)} m²) não comporta nem um módulo "
            f"de {fmt(module.area_m2)} m².",
            details={"available_area_m2": available_area_m2, "module_area_m2": module.area_m2},
        )

    area_limited = required_modules > max_modules_by_area
    module_count = max_modules_by_area if area_limited else required_modules

    installed_power_kwp = module_count * module.power_wp / 1000
    occupied_area_m2 = module_count * module.area_m2
    coverage_ratio = installed_power_kwp / peak_power_kwp

    steps: list[CalculationStep] = [
        CalculationStep(
            code="peak_power",
            description="Potência de pico requerida",
            equation="Pp = Ef / (30 × HSP × TD)",
            reference="Eq. 2",
            substitution=(
                f"{fmt(billable_consumption_kwh)} / (30 × {fmt(hsp)} × {fmt(performance_ratio)})"
            ),
            result=peak_power_kwp,
            unit="kWp",
        ),
        CalculationStep(
            code="module_count",
            description="Quantidade de módulos (arredondada para o inteiro superior)",
            equation="N = ⌈Pp / Pmod⌉",
            reference="Eq. 3",
            substitution=(
                f"{fmt(peak_power_kwp * 1000, 0)} W / {fmt(module.power_wp, 0)} W = "
                f"{fmt(peak_power_kwp * 1000 / module.power_wp)} → {required_modules}"
            ),
            result=required_modules,
            unit="módulos",
        ),
    ]
    if area_limited:
        steps.append(
            CalculationStep(
                code="area_adjustment",
                description=(
                    "Ajuste do arranjo ao limite físico da área disponível "
                    "(compensação parcial do consumo faturável)"
                ),
                equation="N' = ⌊A_disp / A_mod⌋",
                reference="RF07",
                substitution=f"⌊{fmt(available_area_m2)} / {fmt(module.area_m2)}⌋",
                result=module_count,
                unit="módulos",
            )
        )
    steps.extend(
        [
            CalculationStep(
                code="installed_power",
                description="Potência instalada do arranjo",
                equation="Pi = N × Pmod",
                substitution=f"{module_count} × {fmt(module.power_wp, 0)} W",
                result=installed_power_kwp,
                unit="kWp",
            ),
            CalculationStep(
                code="occupied_area",
                description="Área ocupada pelo arranjo",
                equation="A = N × A_mod",
                reference="RF07",
                substitution=(
                    f"{module_count} × {fmt(module.area_m2)} m² "
                    f"(disponível: {fmt(available_area_m2)} m²)"
                ),
                result=occupied_area_m2,
                unit="m²",
            ),
        ]
    )

    return ArraySizing(
        peak_power_kwp=peak_power_kwp,
        required_modules=required_modules,
        module_count=module_count,
        installed_power_kwp=installed_power_kwp,
        occupied_area_m2=occupied_area_m2,
        available_area_m2=available_area_m2,
        area_limited=area_limited,
        coverage_ratio=coverage_ratio,
        steps=tuple(steps),
    )
