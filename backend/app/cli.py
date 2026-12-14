"""Comandos administrativos: ``python -m app.cli seed``."""

from __future__ import annotations

import argparse
import logging
import sys

from app.core.config import get_settings


def _cmd_seed() -> int:
    from app.infra.db.session import get_session_factory
    from app.infra.seed import seed_catalog

    with get_session_factory()() as session:
        counts = seed_catalog(session)
    print(f"Catálogo populado: {counts}")
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=get_settings().log_level)
    parser = argparse.ArgumentParser(prog="app.cli", description="Utilitários da plataforma")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed", help="Popula/atualiza os catálogos de módulos, inversores e tarifas")
    args = parser.parse_args(argv)

    if args.command == "seed":
        return _cmd_seed()
    parser.error("comando desconhecido")
    return 2


if __name__ == "__main__":
    sys.exit(main())
