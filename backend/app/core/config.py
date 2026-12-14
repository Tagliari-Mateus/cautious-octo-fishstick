"""Configurações da aplicação, carregadas de variáveis de ambiente (ou arquivo .env)."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Parâmetros de execução da API."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Plataforma de Pré-dimensionamento Fotovoltaico"
    app_env: str = Field(default="development", description="development | test | production")
    log_level: str = "INFO"
    cors_origins: str = Field(
        default="http://localhost:5173,http://localhost:3000",
        description="Origens permitidas para CORS, separadas por vírgula.",
    )

    database_url: str = Field(
        default="postgresql+psycopg://pv:pv@localhost:5432/pv_sizing",
        description="URL de conexão SQLAlchemy com o PostgreSQL.",
    )

    nasa_power_base_url: str = "https://power.larc.nasa.gov"
    nasa_power_timeout_s: float = Field(
        default=2.5,
        description="Tempo máximo de espera pela API externa (RNF01: simulação em até 3 s).",
    )

    default_module_id: str = "ref-mono-585"
    default_tariff_id: str = "copel-b1-2026"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Instância única das configurações (cacheada por processo)."""
    return Settings()
