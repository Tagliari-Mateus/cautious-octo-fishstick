"""Base declarativa compartilhada pelos modelos ORM e pelo Alembic."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
