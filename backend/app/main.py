"""Ponto de entrada da API REST (FastAPI)."""

from __future__ import annotations

import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.v1.endpoints import health
from app.api.v1.router import router as api_v1_router
from app.core.config import get_settings
from app.domain.errors import DomainError

DESCRIPTION = """
API da plataforma web de apoio ao **pré-dimensionamento de sistemas fotovoltaicos
conectados à rede** em unidades consumidoras do grupo B.

Diferenciais em relação às calculadoras gratuitas analisadas:

* desconto do custo de disponibilidade e exclusão dos meses faturados pelo mínimo;
* taxa de desempenho ajustável e exposta;
* degradação dos módulos e regras da Lei nº 14.300/2022;
* verificação da compatibilidade elétrica módulo–inversor;
* fonte de irradiância informada e memorial de cálculo completo.

A plataforma produz **estimativas iniciais** e não substitui o projeto elétrico
definitivo nem a avaliação de profissional habilitado.
"""


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition", "X-Process-Time-Ms"],
    )

    @app.middleware("http")
    async def add_process_time_header(request: Request, call_next):
        """Expõe o tempo de processamento para acompanhar o RNF01 (≤ 3 s)."""
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - started) * 1000:.1f}"
        return response

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        """Erros de domínio viram 422 com mensagem legível ao usuário."""
        return JSONResponse(
            status_code=422,
            content={"detail": exc.message, "code": exc.code, "details": exc.details},
        )

    app.include_router(health.router)
    app.include_router(api_v1_router)
    return app


app = create_app()
