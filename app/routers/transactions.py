"""Routes transactions (pour l’instant : virement intra-banque utilisateur propriétaire)."""

from typing_extensions import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import transaction_controller
from app.database import get_db
from app.middleware.auth import get_current_user
from app.models.user import User
from app.schemas.transaction import TransactionRead, VirementAnnotated

router = APIRouter(prefix="/api/v1/transactions", tags=["Transactions"])


@router.post(
    "/virement/from/{from_account_id}",
    response_model=TransactionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Effectuer un virement atomique",
    description="Débite le compte source (montant + frais internes) et crédite le destinataire. Les deux lignes sont verrouillées (`SELECT … FOR UPDATE`) dans un ordre fixe.",
    responses={
        400: {"description": "Solde insuffisant ou paramètres invalides"},
        401: {"description": "JWT requis"},
        403: {"description": "Compte gelé/clos ou compte émetteur non possédé par l’utilisateur"},
        404: {"description": "Compte inexistant"},
    },
)
async def virement_route(
    from_account_id: UUID,
    body: VirementAnnotated,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> TransactionRead:
    tx = await transaction_controller.virement(db, user, from_account_id, body)
    return TransactionRead.model_validate(tx)
