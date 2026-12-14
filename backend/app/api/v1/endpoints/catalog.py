"""Consulta aos catálogos de equipamentos e tarifas."""

from fastapi import APIRouter

from app.api.deps import CatalogDep
from app.api.v1.schemas import ConnectionTypeOut, InverterOut, PVModuleOut, TariffOut
from app.domain.entities import ConnectionType

router = APIRouter(prefix="/catalog", tags=["Catálogo"])


@router.get("/modules", response_model=list[PVModuleOut], summary="Módulos fotovoltaicos")
def list_modules(catalog: CatalogDep) -> list[PVModuleOut]:
    return [PVModuleOut.model_validate(m) for m in catalog.list_modules()]


@router.get("/inverters", response_model=list[InverterOut], summary="Inversores")
def list_inverters(catalog: CatalogDep) -> list[InverterOut]:
    return [InverterOut.model_validate(i) for i in catalog.list_inverters()]


@router.get("/tariffs", response_model=list[TariffOut], summary="Tarifas")
def list_tariffs(catalog: CatalogDep) -> list[TariffOut]:
    return [TariffOut.model_validate(t) for t in catalog.list_tariffs()]


@router.get(
    "/connection-types",
    response_model=list[ConnectionTypeOut],
    summary="Tipos de ligação e custo de disponibilidade",
)
def list_connection_types() -> list[ConnectionTypeOut]:
    return [
        ConnectionTypeOut(
            value=ct, label=ct.label_pt_br, availability_cost_kwh=ct.availability_cost_kwh
        )
        for ct in ConnectionType
    ]
