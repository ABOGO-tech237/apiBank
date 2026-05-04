"""Couche persistance : URL async (asyncpg + SSL), moteur SQLAlchemy async, session factory.

« import_models() » force l’enregistrement des modèles sur « Base.metadata » (Alembic, imports).
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


def normalize_database_url(url: str) -> str:
    """Normalise l’URL Postgres vers le dialecte asyncpg attendu par SQLAlchemy asyncio."""
    u = url.strip()
    if u.startswith("postgresql+asyncpg://"):
        return u
    if u.startswith("postgresql://"):
        return "postgresql+asyncpg://" + u.removeprefix("postgresql://")
    msg = "DATABASE_URL must start with postgresql:// ou postgresql+asyncpg://"
    raise ValueError(msg)


DATABASE_URL_ASYNC = normalize_database_url(settings.DATABASE_URL)


class Base(DeclarativeBase):
    """Classe de base déclarative partagée par tous les modèles ORM."""

    pass


engine = create_async_engine(
    DATABASE_URL_ASYNC,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    connect_args={"ssl": False} if settings.ENVIRONMENT == "development" else {"ssl": "require"},
)


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Injection de session async : fermeture automatique ; pas de « commit » global ici."""
    async with AsyncSessionLocal() as session:
        yield session


async def dispose_engine() -> None:
    """Libère le pool de connexions (lifespan shutdown)."""
    await engine.dispose()


def import_models() -> None:
    """Importe « app.models » pour peupler les tables sur « Base.metadata »."""
    from app import models as _models  # noqa: F401

    _models  # pacify linters


import_models()
