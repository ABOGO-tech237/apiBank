#!/usr/bin/env python
"""Script pour créer les tables sans Alembic (mode développement local)."""

import os
import sys

from sqlalchemy import create_engine

# Configurer les variables d'environnement
os.environ.setdefault("DATABASE_URL", "postgresql://apibank:password@localhost:5432/apibank")

from app.database import Base, normalize_database_url
from app.config import settings

def create_all_tables():
    """Crée toutes les tables via SQLAlchemy."""
    # Convertir l'URL async vers sync
    sync_url = normalize_database_url(settings.DATABASE_URL).replace(
        "postgresql+asyncpg://", "postgresql://"
    )

    print(f"🔌 Connecting to: {sync_url[:50]}...")

    try:
        engine = create_engine(sync_url, echo=True)

        print("\n📋 Creating tables from metadata...")
        Base.metadata.create_all(engine)

        print("\n✅ All tables created successfully!")

        # Vérifier les tables
        with engine.connect() as conn:
            tables = conn.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema='public'"
            )
            print("\n📊 Tables in database:")
            for (table,) in tables:
                print(f"  ✓ {table}")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
    finally:
        engine.dispose()

if __name__ == "__main__":
    create_all_tables()
