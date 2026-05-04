"""Routes comptes : lecture minimale (« /me ») pour un client JWT authentifié."""

from typing import List
from typing_extensions import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import account_controller
from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.account import AccountRead

router = APIRouter(prefix="/api/v1/accounts", tags=["Comptes"])


@router.get(
    "/me",
    summary="Lister mes comptes",
    description=(
        "Retourne les comptes liés au porteur du JWT Bearer (soldes convertis et exposés en FCFA)."
    ),
    responses={
        401: {"description": "JWT requis"},
    },
)
async def my_accounts(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> List[AccountRead]:
    accounts = await account_controller.list_accounts_for_user(db, user.id)
    return [AccountRead.model_validate(acc) for acc in accounts]
