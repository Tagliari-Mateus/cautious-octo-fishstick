"""Cliente da API NASA POWER (climatologia de irradiação no plano horizontal).

Endpoint utilizado: ``/api/temporal/climatology/point`` com o parâmetro
``ALLSKY_SFC_SW_DWN`` (irradiação global horizontal, em kWh/m²·dia para a
comunidade ``RE``). O valor diário médio de cada mês corresponde às horas de
sol pleno (HSP) empregadas na Equação 2.
"""

from __future__ import annotations

import httpx

from app.domain.entities import IrradianceData, IrradianceSource
from app.services.irradiance.errors import IrradianceProviderError

MONTH_KEYS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
PARAMETER = "ALLSKY_SFC_SW_DWN"
# Valor sentinela usado pela NASA POWER para dados ausentes.
FILL_VALUE = -999.0


class NasaPowerClient:
    """Provedor primário de irradiância (implementa ``IrradianceProvider``)."""

    def __init__(self, base_url: str, timeout_s: float, client: httpx.Client | None = None) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_s = timeout_s
        self._client = client

    def fetch(self, latitude: float, longitude: float) -> IrradianceData:
        params = {
            "parameters": PARAMETER,
            "community": "RE",
            "latitude": latitude,
            "longitude": longitude,
            "format": "JSON",
        }
        url = f"{self._base_url}/api/temporal/climatology/point"
        try:
            if self._client is not None:
                response = self._client.get(url, params=params, timeout=self._timeout_s)
            else:
                with httpx.Client(timeout=self._timeout_s) as client:
                    response = client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPError as exc:
            raise IrradianceProviderError(f"Falha na consulta à NASA POWER: {exc}") from exc
        except ValueError as exc:
            raise IrradianceProviderError("Resposta da NASA POWER não é um JSON válido.") from exc

        return parse_climatology(payload, latitude, longitude)


def parse_climatology(payload: dict, latitude: float, longitude: float) -> IrradianceData:
    """Converte a resposta JSON da NASA POWER em ``IrradianceData``."""
    try:
        values = payload["properties"]["parameter"][PARAMETER]
        monthly = tuple(float(values[key]) for key in MONTH_KEYS)
    except (KeyError, TypeError, ValueError) as exc:
        raise IrradianceProviderError("Resposta da NASA POWER em formato inesperado.") from exc

    if any(v <= 0 or v == FILL_VALUE for v in monthly):
        raise IrradianceProviderError("A NASA POWER não possui dados válidos para a coordenada.")

    annual = float(values.get("ANN", sum(monthly) / 12))
    if annual <= 0:
        annual = sum(monthly) / 12

    return IrradianceData(
        latitude=latitude,
        longitude=longitude,
        monthly_hsp=monthly,
        annual_hsp=annual,
        source=IrradianceSource.NASA_POWER,
        source_description="NASA POWER (climatologia, irradiação global horizontal)",
        is_approximate=False,
    )
