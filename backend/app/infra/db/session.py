"""Fábrica de sessões do banco de dados."""

from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Engine única por processo, com verificação de conexões ociosas."""
    return create_engine(get_settings().database_url, pool_pre_ping=True, future=True)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def session_scope() -> Generator[Session, None, None]:
    """Gerador de sessão para injeção de dependência no FastAPI."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
