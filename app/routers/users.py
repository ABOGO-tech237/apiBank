"""Router HTTP utilisateurs (logique dans ``app.controllers.user_controller`` )."""

from typing import Optional
from typing_extensions import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import user_controller
from app.database import get_db
from app.middleware.auth import get_current_admin_user, get_current_user
from app.models.user import User, UserRole, UserStatus
from app.schemas.user import SuspendAnnotated, UserCreateAnnotated, UserList, UserRead, UserUpdate
from app.middleware.rate_limit import limiter
from app.utils.pagination import pagination_has_more

router = APIRouter(prefix="/api/v1/users", tags=["Utilisateurs"])


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un utilisateur",
    description="Inscription avec création automatique d'un compte courant (statut utilisateur initial: en attente).",
    responses={
        400: {"description": "E-mail ou téléphone déjà utilisé"},
        422: {"description": "Erreur de validation (ex : téléphone +237 incorrect)"},
    },
)
@limiter.limit("30/minute")
async def create_user_route(
    request: Request,
    data: UserCreateAnnotated,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserRead:
    user = await user_controller.create_user(db, data)
    return UserRead.model_validate(user)


@router.get(
    "",
    response_model=UserList,
    summary="Lister les utilisateurs",
    description="Liste paginée réservée aux administrateurs, avec filtres optionnels.",
    responses={
        401: {"description": "JWT manquant ou invalide"},
        403: {"description": "Réservé aux administrateurs"},
    },
)
async def list_users(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_admin_user)],
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    role: Optional[UserRole] = Query(None),
    status: Optional[UserStatus] = Query(None, description="Filtrer sur le statut"),
) -> UserList:
    users, total = await user_controller.get_all_users(db, skip, limit, role, status)
    return UserList(
        data=[UserRead.model_validate(u) for u in users],
        total=total,
        skip=skip,
        limit=limit,
        has_more=pagination_has_more(skip, limit, total),
    )


def _authorize_self_or_admin(user_id: UUID, current: User) -> None:
    if current.role == UserRole.admin:
        return
    if user_id != current.id:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "UNAUTHORIZED_OPERATION",
                "message": "Vous ne pouvez modifier que votre propre compte",
                "field": "user_id",
            },
        )


@router.get(
    "/{user_id}",
    response_model=UserRead,
    summary="Détail utilisateur",
    responses={
        401: {"description": "JWT manquant ou invalide"},
        403: {"description": "Accès refusé"},
        404: {"description": "Utilisateur introuvable"},
    },
)
async def get_user(
    user_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserRead:
    if current_user.role != UserRole.admin and current_user.id != user_id:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "UNAUTHORIZED_OPERATION",
                "message": "Accès non autorisé au profil demandé",
                "field": "user_id",
            },
        )
    user = await user_controller.get_user_by_id(db, user_id)
    return UserRead.model_validate(user)


@router.put(
    "/{user_id}",
    response_model=UserRead,
    summary="Modifier un utilisateur",
    responses={
        401: {"description": "JWT manquant ou invalide"},
        403: {"description": "Accès refusé"},
        404: {"description": "Utilisateur introuvable"},
    },
)
async def update_user_route(
    user_id: UUID,
    data: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserRead:
    _authorize_self_or_admin(user_id, current_user)
    user = await user_controller.update_user(db, user_id, data)
    return UserRead.model_validate(user)


@router.post(
    "/{user_id}/suspend",
    response_model=UserRead,
    summary="Suspendre un utilisateur",
    responses={
        401: {"description": "JWT manquant ou invalide"},
        403: {"description": "Réservé aux administrateurs"},
        404: {"description": "Utilisateur introuvable"},
    },
)
async def suspend_route(
    user_id: UUID,
    body: SuspendAnnotated,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_admin_user)],
) -> UserRead:
    user = await user_controller.suspend_user(db, user_id, body.reason)
    return UserRead.model_validate(user)


@router.post(
    "/{user_id}/activate",
    response_model=UserRead,
    summary="Activer un utilisateur",
    responses={
        401: {"description": "JWT manquant ou invalide"},
        403: {"description": "Réservé aux administrateurs"},
        404: {"description": "Utilisateur introuvable"},
    },
)
async def activate_route(
    user_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_admin_user)],
) -> UserRead:
    user = await user_controller.activate_user(db, user_id)
    return UserRead.model_validate(user)
