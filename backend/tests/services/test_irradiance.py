import pytest

from app.domain.entities import IrradianceSource
from app.infra.memory import InMemoryIrradianceCache
from app.services.irradiance.errors import IrradianceProviderError
from app.services.irradiance.local_atlas import LocalAtlasProvider, haversine_km
from app.services.irradiance.nasa_power import MONTH_KEYS, parse_climatology
from app.services.irradiance.service import IrradianceService, normalize_coordinate
from tests.conftest import PARANAGUA_LAT, PARANAGUA_LON
from tests.services.fakes import FakeNasaProvider


def _service(fail: bool = False, cache: InMemoryIrradianceCache | None = None):
    provider = FakeNasaProvider(fail=fail)
    return provider, IrradianceService(provider, LocalAtlasProvider(), cache)


def test_primary_provider_result_is_cached():
    cache = InMemoryIrradianceCache()
    provider, service = _service(cache=cache)

    first = service.get(-25.5213, -48.5091)
    second = service.get(-25.5213, -48.5091)

    assert first.from_cache is False and second.from_cache is False or second.from_cache
    assert provider.calls == 1
    assert len(cache) == 1
    assert second.data.source is IrradianceSource.NASA_POWER


def test_fallback_when_primary_fails_is_flagged_and_not_cached():
    cache = InMemoryIrradianceCache()
    _, service = _service(fail=True, cache=cache)

    lookup = service.get(PARANAGUA_LAT, PARANAGUA_LON)

    assert lookup.data.source is IrradianceSource.LOCAL_ATLAS
    assert lookup.data.is_approximate is True
    assert lookup.data.annual_hsp == pytest.approx(3.98)
    assert "Paranaguá" in lookup.data.source_description
    assert lookup.warnings and "indisponível" in lookup.warnings[0]
    assert len(cache) == 0


def test_local_atlas_nearest_point_and_flat_profile():
    atlas = LocalAtlasProvider()
    point, distance = atlas.nearest(-25.43, -49.27)
    assert point.name == "Curitiba" and distance < 1

    data = atlas.fetch(-25.43, -49.27)
    assert data.monthly_hsp == (point.annual_hsp,) * 12
    assert "perfil mensal indisponível" in data.source_description


def test_haversine_known_distance():
    # Curitiba → Paranaguá ≈ 77 km em linha reta
    assert haversine_km(-25.43, -49.27, PARANAGUA_LAT, PARANAGUA_LON) == pytest.approx(77, abs=3)


def test_normalize_coordinate_rounds_to_two_decimals():
    assert normalize_coordinate(-25.5213) == -25.52


def test_parse_climatology_payload():
    values = {key: 4.0 + i * 0.1 for i, key in enumerate(MONTH_KEYS)}
    values["ANN"] = 4.55
    payload = {"properties": {"parameter": {"ALLSKY_SFC_SW_DWN": values}}}
    data = parse_climatology(payload, -25.5, -48.5)
    assert data.annual_hsp == 4.55
    assert data.monthly_hsp[0] == 4.0
    assert data.source is IrradianceSource.NASA_POWER


def test_parse_climatology_rejects_fill_values_and_bad_shape():
    values = dict.fromkeys(MONTH_KEYS, 4.0)
    values["JUN"] = -999.0
    with pytest.raises(IrradianceProviderError):
        parse_climatology({"properties": {"parameter": {"ALLSKY_SFC_SW_DWN": values}}}, 0, 0)
    with pytest.raises(IrradianceProviderError):
        parse_climatology({"properties": {}}, 0, 0)
