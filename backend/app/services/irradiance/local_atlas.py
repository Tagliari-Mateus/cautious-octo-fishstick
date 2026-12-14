"""Base local de irradiância para contingência (RNF04).

Quando a NASA POWER está indisponível e não há valor em cache, o serviço
recorre a uma tabela embarcada de pontos de referência (baseada no Atlas
Brasileiro de Energia Solar) e devolve o ponto mais próximo por distância de
Haversine, sinalizando ao usuário que o valor é aproximado.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from importlib import resources

from app.domain.entities import IrradianceData, IrradianceSource
from app.services.irradiance.errors import IrradianceProviderError

EARTH_RADIUS_KM = 6371.0


@dataclass(frozen=True)
class AtlasPoint:
    name: str
    state: str
    latitude: float
    longitude: float
    annual_hsp: float
    monthly_hsp: tuple[float, ...] | None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distância em km entre duas coordenadas sobre a esfera terrestre."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def load_default_points() -> tuple[AtlasPoint, ...]:
    """Carrega a tabela embarcada ``data/local_atlas.json``."""
    raw = (
        resources.files("app.services.irradiance.data")
        .joinpath("local_atlas.json")
        .read_text(encoding="utf-8")
    )
    return parse_points(json.loads(raw))


def parse_points(payload: dict) -> tuple[AtlasPoint, ...]:
    return tuple(
        AtlasPoint(
            name=item["name"],
            state=item["state"],
            latitude=float(item["latitude"]),
            longitude=float(item["longitude"]),
            annual_hsp=float(item["annual_hsp"]),
            monthly_hsp=tuple(float(v) for v in item["monthly_hsp"])
            if item.get("monthly_hsp")
            else None,
        )
        for item in payload["points"]
    )


class LocalAtlasProvider:
    """Provedor de contingência (implementa ``IrradianceProvider``)."""

    def __init__(self, points: tuple[AtlasPoint, ...] | None = None) -> None:
        self._points = points if points is not None else load_default_points()
        if not self._points:
            raise IrradianceProviderError("A base local de irradiância está vazia.")

    def nearest(self, latitude: float, longitude: float) -> tuple[AtlasPoint, float]:
        """Ponto mais próximo e sua distância em km."""
        best = min(
            self._points,
            key=lambda p: haversine_km(latitude, longitude, p.latitude, p.longitude),
        )
        return best, haversine_km(latitude, longitude, best.latitude, best.longitude)

    def fetch(self, latitude: float, longitude: float) -> IrradianceData:
        point, distance_km = self.nearest(latitude, longitude)
        monthly = point.monthly_hsp or tuple([point.annual_hsp] * 12)
        profile_note = (
            "" if point.monthly_hsp else "; perfil mensal indisponível, média anual replicada"
        )
        return IrradianceData(
            latitude=latitude,
            longitude=longitude,
            monthly_hsp=monthly,
            annual_hsp=point.annual_hsp,
            source=IrradianceSource.LOCAL_ATLAS,
            source_description=(
                f"Base local aproximada — ponto de referência {point.name}/{point.state} "
                f"a {distance_km:.0f} km{profile_note}"
            ),
            is_approximate=True,
        )
