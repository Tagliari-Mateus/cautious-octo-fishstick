"""Serviço de irradiância: provedor externo → cache local → base de contingência.

Fluxo (RF05 e RNF04):

1. consulta o cache (coordenada arredondada a duas casas decimais);
2. em caso de ausência, consulta o provedor primário (NASA POWER) e grava no cache;
3. se o provedor falhar, recorre à base local aproximada e sinaliza ao usuário.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.domain.entities import IrradianceData
from app.services.irradiance.errors import IrradianceProviderError
from app.services.ports import IrradianceCacheRepository, IrradianceProvider

logger = logging.getLogger(__name__)

COORDINATE_PRECISION = 2


def normalize_coordinate(value: float) -> float:
    """Arredonda a coordenada para compor a chave do cache (~1 km de resolução)."""
    return round(float(value), COORDINATE_PRECISION)


@dataclass(frozen=True)
class IrradianceLookup:
    """Resultado da consulta, com a origem efetiva e avisos ao usuário."""

    data: IrradianceData
    from_cache: bool
    warnings: tuple[str, ...] = field(default_factory=tuple)


class IrradianceService:
    def __init__(
        self,
        primary: IrradianceProvider,
        fallback: IrradianceProvider,
        cache: IrradianceCacheRepository | None = None,
    ) -> None:
        self._primary = primary
        self._fallback = fallback
        self._cache = cache

    def get(self, latitude: float, longitude: float) -> IrradianceLookup:
        lat, lon = normalize_coordinate(latitude), normalize_coordinate(longitude)

        if self._cache is not None:
            cached = self._cache.get(lat, lon)
            if cached is not None:
                return IrradianceLookup(data=cached, from_cache=True)

        try:
            data = self._primary.fetch(lat, lon)
        except IrradianceProviderError as exc:
            logger.warning("Provedor primário de irradiância indisponível: %s", exc)
            fallback_data = self._fallback.fetch(lat, lon)
            return IrradianceLookup(
                data=fallback_data,
                from_cache=False,
                warnings=(
                    "Base externa de irradiância indisponível; utilizados valores aproximados "
                    f"da base local ({fallback_data.source_description}).",
                ),
            )

        if self._cache is not None:
            try:
                self._cache.save(data)
            except Exception:  # noqa: BLE001 - falha de cache não deve impedir a simulação
                logger.exception("Falha ao gravar irradiância no cache")
        return IrradianceLookup(data=data, from_cache=False)
