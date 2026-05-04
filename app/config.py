"""Configuration runtime via variables d’environnement / fichier « .env » (pydantic-settings).

Les secrets (SECRET_KEY, DATABASE_URL…) ne doivent jamais être versionnés : utiliser « .env » local
ou les variables du dashboard Render.
"""

from typing import Optional, List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Paramètres chargés une fois au démarrage ; modifiables par l’environnement."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = Field(
        description="URL PostgreSQL (postgresql:// ou postgresql+asyncpg://), ex. Neon.",
    )
    SECRET_KEY: str = Field(
        description="Clé signant les JWT (longueur ≥ 32 caractères recommandée).",
    )
    ALGORITHM: str = Field(default="HS256", description="Algorithme de signature JWT.")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        description="Durée de vie du jeton d’accès (minutes).",
    )
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        default=7,
        description="Durée de vie du jeton de rafraîchissement (jours).",
    )
    ENVIRONMENT: str = Field(
        default="development",
        description='« development » ou « production » (désactive /docs en prod).',
    )
    APP_NAME: str = Field(default="APIBank", description="Titre affiché dans OpenAPI.")
    ALLOWED_ORIGINS: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        description="Origines CORS autorisées, séparées par des virgules.",
    )
    ADMIN_BOOTSTRAP_EMAIL: Optional[str] = Field(
        default=None,
        description="Si défini avec le mot de passe, crée un admin au démarrage s’il n’existe pas.",
    )
    ADMIN_BOOTSTRAP_PASSWORD: Optional[str] = Field(
        default=None,
        description="Mot de passe initial de l’admin bootstrap (à changer ensuite).",
    )
    ADMIN_BOOTSTRAP_PHONE: Optional[str] = Field(
        default=None,
        description="Téléphone +237XXXXXXXXX pour l’admin bootstrap ; sinon valeur interne par défaut.",
    )
    ADMIN_BOOTSTRAP_FULL_NAME: Optional[str] = Field(
        default=None,
        description="Nom complet affiché pour l’admin bootstrap.",
    )

    def cors_origins_list(self) -> List[str]:
        """Découpe ALLOWED_ORIGINS en liste sans espaces superflus."""
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


settings = Settings()
