"""Implementações em memória das portas, usadas em testes e em execuções sem banco."""

from __future__ import annotations

from collections.abc import Iterable

from app.domain.entities import Inverter, IrradianceData, PVModule, Tariff


class InMemoryCatalogRepository:
    def __init__(
        self,
        modules: Iterable[PVModule] = (),
        inverters: Iterable[Inverter] = (),
        tariffs: Iterable[Tariff] = (),
    ) -> None:
        self._modules = {m.id: m for m in modules}
        self._inverters = list(inverters)
        self._tariffs = {t.id: t for t in tariffs}

    def list_modules(self) -> list[PVModule]:
        return sorted(self._modules.values(), key=lambda m: m.power_wp)

    def get_module(self, module_id: str) -> PVModule | None:
        return self._modules.get(module_id)

    def list_inverters(self) -> list[Inverter]:
        return sorted(self._inverters, key=lambda i: i.nominal_ac_power_w)

    def list_tariffs(self) -> list[Tariff]:
        return list(self._tariffs.values())

    def get_tariff(self, tariff_id: str) -> Tariff | None:
        return self._tariffs.get(tariff_id)


class InMemoryIrradianceCache:
    def __init__(self) -> None:
        self._items: dict[tuple[float, float], IrradianceData] = {}

    def get(self, latitude: float, longitude: float) -> IrradianceData | None:
        return self._items.get((latitude, longitude))

    def save(self, data: IrradianceData) -> None:
        self._items[(data.latitude, data.longitude)] = data

    def __len__(self) -> int:
        return len(self._items)
