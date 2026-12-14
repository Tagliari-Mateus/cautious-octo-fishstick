"""Carga inicial dos catálogos (módulos, inversores e tarifas) a partir de arquivos JSON.

A operação é idempotente: registros existentes são atualizados pelo ``id``.
"""

from __future__ import annotations

import json
import logging
from datetime import date
from importlib import resources

from sqlalchemy.orm import Session

from app.domain.entities import Inverter, PVModule, Tariff
from app.infra.db.models import InverterModel, PVModuleModel, TariffModel

logger = logging.getLogger(__name__)


def _load(name: str) -> list[dict]:
    raw = resources.files("app.infra.seed_data").joinpath(name).read_text(encoding="utf-8")
    return json.loads(raw)["items"]


def seed_catalog(session: Session) -> dict[str, int]:
    """Insere ou atualiza os catálogos. Retorna a contagem por tabela."""
    counts = {"pv_modules": 0, "inverters": 0, "tariffs": 0}

    for item in _load("modules.json"):
        session.merge(PVModuleModel(**item, active=True))
        counts["pv_modules"] += 1

    for item in _load("inverters.json"):
        session.merge(InverterModel(**item, active=True))
        counts["inverters"] += 1

    for item in _load("tariffs.json"):
        payload = {**item, "reference_date": date.fromisoformat(item["reference_date"])}
        session.merge(TariffModel(**payload, active=True))
        counts["tariffs"] += 1

    session.commit()
    logger.info("Catálogo atualizado: %s", counts)
    return counts


# --------------------------------------------------------------------------- #
# Entidades de domínio a partir dos mesmos arquivos (uso em testes e sem banco)
# --------------------------------------------------------------------------- #


def load_module_entities() -> list[PVModule]:
    return [PVModule(**item) for item in _load("modules.json")]


def load_inverter_entities() -> list[Inverter]:
    return [Inverter(**item) for item in _load("inverters.json")]


def load_tariff_entities() -> list[Tariff]:
    return [
        Tariff(**{**item, "reference_date": date.fromisoformat(item["reference_date"])})
        for item in _load("tariffs.json")
    ]
