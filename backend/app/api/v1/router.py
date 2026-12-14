"""Agrupa os roteadores da versão 1 da API."""

from fastapi import APIRouter

from app.api.v1.endpoints import catalog, irradiance, simulations

router = APIRouter(prefix="/api/v1")
router.include_router(simulations.router)
router.include_router(catalog.router)
router.include_router(irradiance.router)
