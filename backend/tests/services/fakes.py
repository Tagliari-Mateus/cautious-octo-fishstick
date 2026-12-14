"""Dublês da camada de irradiância usados nos testes de serviço e de API."""

from __future__ import annotations

from app.domain.entities import IrradianceData, IrradianceSource
from app.services.irradiance.errors import IrradianceProviderError
from tests.conftest import PARANAGUA_MONTHLY_HSP


class FakeNasaProvider:
    """Devolve os dados de Paranaguá para qualquer coordenada, contando as chamadas."""

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.calls = 0

    def fetch(self, latitude: float, longitude: float) -> IrradianceData:
        self.calls += 1
        if self.fail:
            raise IrradianceProviderError("simulação de indisponibilidade")
        return IrradianceData(
            latitude=latitude,
            longitude=longitude,
            monthly_hsp=PARANAGUA_MONTHLY_HSP,
            annual_hsp=3.98,
            source=IrradianceSource.NASA_POWER,
            source_description="NASA POWER (dublê de teste)",
        )
