"""Consulta isolada de irradiância (caso de uso "Consultar irradiância local")."""

from fastapi import APIRouter, Query

from app.api.deps import IrradianceDep
from app.api.v1.schemas import IrradianceOut

router = APIRouter(prefix="/irradiance", tags=["Irradiância"])


@router.get("", response_model=IrradianceOut, summary="Horas de sol pleno por coordenada")
def get_irradiance(
    service: IrradianceDep,
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
) -> IrradianceOut:
    lookup = service.get(latitude, longitude)
    data = IrradianceOut.model_validate(lookup.data)
    return data.model_copy(update={"from_cache": lookup.from_cache})
