"""Caso de uso "Simular dimensionamento".

Resolve as dependências externas (irradiância, catálogo e tarifa) e delega o
cálculo ao motor de domínio. É a única camada que conhece tanto os
repositórios quanto o domínio.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from app.domain.entities import (
    ConnectionType,
    Inverter,
    IrradianceData,
    PVModule,
    Tariff,
)
from app.domain.errors import InvalidInputError
from app.domain.simulation import (
    SimulationInput,
    SimulationPremises,
    SimulationResult,
    run_simulation,
)
from app.services.irradiance.service import IrradianceService
from app.services.ports import CatalogRepository


@dataclass(frozen=True)
class TariffOverride:
    """Componentes tarifárias informadas diretamente pelo usuário."""

    energy_tariff_brl_kwh: float
    tusd_fio_b_brl_kwh: float
    distributor: str = "Informada pelo usuário"


@dataclass(frozen=True)
class SimulationCommand:
    """Entradas do caso de uso, já validadas pela camada de API (RF01 e RF02)."""

    monthly_consumption_kwh: tuple[float, ...]
    connection_type: ConnectionType
    latitude: float
    longitude: float
    available_area_m2: float
    premises: SimulationPremises
    module_id: str | None = None
    tariff_id: str | None = None
    tariff_override: TariffOverride | None = None


@dataclass(frozen=True)
class SimulationOutcome:
    """Resultado do caso de uso, com o contexto necessário à resposta e ao relatório."""

    result: SimulationResult
    irradiance: IrradianceData
    irradiance_from_cache: bool
    module: PVModule
    inverters_evaluated: int
    tariff: Tariff
    premises: SimulationPremises
    command: SimulationCommand
    elapsed_ms: float
    warnings: tuple[str, ...] = field(default_factory=tuple)


class SimulationService:
    def __init__(
        self,
        catalog: CatalogRepository,
        irradiance: IrradianceService,
        default_module_id: str,
        default_tariff_id: str,
    ) -> None:
        self._catalog = catalog
        self._irradiance = irradiance
        self._default_module_id = default_module_id
        self._default_tariff_id = default_tariff_id

    def simulate(self, command: SimulationCommand) -> SimulationOutcome:
        started = time.perf_counter()

        module = self._resolve_module(command.module_id)
        tariff = self._resolve_tariff(command)
        inverters: list[Inverter] = self._catalog.list_inverters()
        lookup = self._irradiance.get(command.latitude, command.longitude)

        result = run_simulation(
            SimulationInput(
                monthly_consumption_kwh=command.monthly_consumption_kwh,
                connection_type=command.connection_type,
                available_area_m2=command.available_area_m2,
                irradiance=lookup.data,
                module=module,
                inverters=inverters,
                tariff=tariff,
                premises=command.premises,
            )
        )

        elapsed_ms = (time.perf_counter() - started) * 1000
        return SimulationOutcome(
            result=result,
            irradiance=lookup.data,
            irradiance_from_cache=lookup.from_cache,
            module=module,
            inverters_evaluated=len(result.inverter.evaluations),
            tariff=tariff,
            premises=command.premises,
            command=command,
            elapsed_ms=elapsed_ms,
            warnings=(*lookup.warnings, *result.warnings),
        )

    def _resolve_module(self, module_id: str | None) -> PVModule:
        wanted = module_id or self._default_module_id
        module = self._catalog.get_module(wanted)
        if module is None:
            raise InvalidInputError(
                f"Módulo fotovoltaico '{wanted}' não encontrado no catálogo.",
                details={"module_id": wanted},
            )
        return module

    def _resolve_tariff(self, command: SimulationCommand) -> Tariff:
        if command.tariff_override is not None:
            override = command.tariff_override
            reference = self._catalog.get_tariff(command.tariff_id or self._default_tariff_id)
            return Tariff(
                id="user_provided",
                distributor=override.distributor,
                state=reference.state if reference else "",
                subgroup="B1",
                energy_tariff_brl_kwh=override.energy_tariff_brl_kwh,
                tusd_fio_b_brl_kwh=override.tusd_fio_b_brl_kwh,
                reference_date=reference.reference_date if reference else _today(),
                source="Valores informados pelo usuário",
            )
        wanted = command.tariff_id or self._default_tariff_id
        tariff = self._catalog.get_tariff(wanted)
        if tariff is None:
            raise InvalidInputError(
                f"Tarifa '{wanted}' não encontrada no catálogo.", details={"tariff_id": wanted}
            )
        return tariff


def _today():
    from datetime import date

    return date.today()
