"""Pilotage supervision : routes protégées par ``get_current_admin_user``."""

from typing_extensions import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import admin_controller
from app.database import get_db
from app.middleware.auth import get_current_admin_user
from app.models.user import User

router = APIRouter(prefix="/api/v1/admin", tags=["Administration"])


@router.get(
    "/dashboard",
    summary="Tableau de bord administration",
    description=(
        "Statistiques agrégées : volume du jour UTC, utilisateurs total/actifs et somme globale "
        "des soldes (« centimes » convertis pour la réponse en FCFA)."
    ),
    responses={
        401: {"description": "JWT manquant ou invalide"},
        403: {"description": "Réservé aux administrateurs"},
    },
)
async def dashboard(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_admin_user)],
) -> dict:
    return await admin_controller.get_dashboard_stats(db)
