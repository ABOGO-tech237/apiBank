"""Environnement Alembic synchrone (`psycopg2`) : lit ``DATABASE_URL`` via ``normalize_database_url``.

À l'exécution, la même URL métier que FastAPI mais sans ``+asyncpg`` pour le migreur.
"""

from __future__ import annotations

import os

from alembic import context
from sqlalchemy import create_engine

from app.database import Base, normalize_database_url

target_metadata = Base.metadata


def _sync_database_url(raw: str) -> str:
    """Réécrit une URL async vers un driver synchrone Postgres compris par Alembic."""
    normalized = normalize_database_url(raw.strip())
    if "+asyncpg" not in normalized:
        raise RuntimeError("Alembic attend une URL Postgres async/asyncpg depuis DATABASE_URL.")
    sync_url = normalized.replace("postgresql+asyncpg://", "postgresql://")
    return sync_url


def run_migrations_offline() -> None:
    """Mode script SQL « sans connexion vivante » (rare pour ce projet mais supporté Alembic )."""
    url = _sync_database_url(os.environ["DATABASE_URL"])
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Mode standard : création ENGINE synchrones et application des fichiers dans ``versions``."""
    url = _sync_database_url(os.environ["DATABASE_URL"])
    connectable = create_engine(url, pool_pre_ping=True)

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
