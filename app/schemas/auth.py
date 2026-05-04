"""Structures de payloads authentification (sortie login et entrée refresh)."""

from pydantic import BaseModel

from app.schemas.user import UserRead


class TokenResponse(BaseModel):
    """Réponse login : jetons ``access_token`` / ``refresh_token``, type Bearer et vue ``UserRead``."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserRead


class RefreshRequest(BaseModel):
    """Body ``POST /api/v1/auth/refresh``."""

    refresh_token: str