"""Injeção de dependências da API.

Cada provedor abaixo pode ser substituído em testes via
``app.dependency_overrides``, o que permite exercitar a API sem banco de
dados nem acesso à rede.
"""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.infra.db.repositories import SqlCatalogRepository, SqlIrradianceCacheRepository
from app.infra.db.session import session_scope
from app.services.irradiance.local_atlas import LocalAtlasProvider
from app.services.irradiance.nasa_power import NasaPowerClient
from app.services.irradiance.service import IrradianceService
from app.services.ports import CatalogRepository
from app.services.report import ReportService
from app.services.simulation_service import SimulationService


def get_db() -> Generator[Session, None, None]:
    yield from session_scope()


SettingsDep = Annotated[Settings, Depends(get_settings)]
DbDep = Annotated[Session, Depends(get_db)]


def get_catalog_repository(db: DbDep) -> CatalogRepository:
    return SqlCatalogRepository(db)


@lru_cache
def get_local_atlas() -> LocalAtlasProvider:
    """Base local de contingência, carregada uma única vez por processo."""
    return LocalAtlasProvider()


def get_irradiance_service(db: DbDep, settings: SettingsDep) -> IrradianceService:
    return IrradianceService(
        primary=NasaPowerClient(settings.nasa_power_base_url, settings.nasa_power_timeout_s),
        fallback=get_local_atlas(),
        cache=SqlIrradianceCacheRepository(db),
    )


CatalogDep = Annotated[CatalogRepository, Depends(get_catalog_repository)]
IrradianceDep = Annotated[IrradianceService, Depends(get_irradiance_service)]


def get_simulation_service(
    catalog: CatalogDep, irradiance: IrradianceDep, settings: SettingsDep
) -> SimulationService:
    return SimulationService(
        catalog=catalog,
        irradiance=irradiance,
        default_module_id=settings.default_module_id,
        default_tariff_id=settings.default_tariff_id,
    )


@lru_cache
def get_report_service() -> ReportService:
    return ReportService()


SimulationDep = Annotated[SimulationService, Depends(get_simulation_service)]
ReportDep = Annotated[ReportService, Depends(get_report_service)]
