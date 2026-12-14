"""Verificação de disponibilidade da API."""

from fastapi import APIRouter

from app import __version__
from app.api.deps import SettingsDep
from app.api.v1.schemas import HealthResponse

router = APIRouter(tags=["Saúde"])


@router.get("/health", response_model=HealthResponse, summary="Estado da API")
def health(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(status="ok", version=__version__, environment=settings.app_env)
