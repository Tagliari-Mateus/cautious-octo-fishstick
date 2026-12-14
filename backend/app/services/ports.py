"""Portas (interfaces) que a camada de aplicação exige da infraestrutura.

Definidas como ``Protocol`` para que o motor de cálculo e os serviços possam
ser testados com implementações em memória, sem banco de dados nem rede
(RNF05).
"""

from __future__ import annotations

from typing import Protocol

from app.domain.entities import Inverter, IrradianceData, PVModule, Tariff


class CatalogRepository(Protocol):
    """Acesso aos catálogos de módulos, inversores e tarifas."""

    def list_modules(self) -> list[PVModule]: ...

    def get_module(self, module_id: str) -> PVModule | None: ...

    def list_inverters(self) -> list[Inverter]: ...

    def list_tariffs(self) -> list[Tariff]: ...

    def get_tariff(self, tariff_id: str) -> Tariff | None: ...


class IrradianceCacheRepository(Protocol):
    """Cache local de irradiância, que mantém a operação sem a base externa (RNF04)."""

    def get(self, latitude: float, longitude: float) -> IrradianceData | None: ...

    def save(self, data: IrradianceData) -> None: ...


class IrradianceProvider(Protocol):
    """Fonte de dados de irradiância para uma coordenada."""

    def fetch(self, latitude: float, longitude: float) -> IrradianceData: ...
