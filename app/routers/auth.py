"""Authentification JWT : login (OAuth2 Password) et rafraîchissement du jeton d’accès."""

from typing_extensions import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import user_controller
from app.database import get_db
from app.middleware.rate_limit import limiter
from app.models.user import UserStatus
from app.schemas.auth import RefreshRequest, TokenResponse
from app.schemas.user import UserRead
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentification"])


@router.post(
    "/login",
    summary="Connexion JWT",
    description="Reçoit un formulaire OAuth2 Password (champ **username** = e-mail) ; sortie : access + refresh + profil.",
    responses={
        401: {"description": "Identifiants invalides"},
        403: {"description": "Utilisateur suspendu ou clos"},
    },
)
@limiter.limit("20/minute")
async def login(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> TokenResponse:
    user = await user_controller.get_user_by_email(db, form_data.username)
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail={
                "code": "UNAUTHORIZED_OPERATION",
                "message": "Email ou mot de passe incorrect",
                "field": None,
            },
        )
    if user.status in (UserStatus.suspended, UserStatus.closed):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "ACCOUNT_SUSPENDED",
                "message": "Ce compte ne peut pas se connecter",
                "field": None,
            },
        )
    token = create_access_token({"sub": str(user.id)})
    refresh = create_refresh_token(user.id)
    return TokenResponse(access_token=token, refresh_token=refresh, user=UserRead.model_validate(user))


@router.post(
    "/refresh",
    summary="Rafraichir le JWT",
)
@limiter.limit("30/minute")
async def refresh_token_route(request: Request, body: RefreshRequest) -> dict:
    payload = decode_token(body.refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=401,
            detail={
                "code": "UNAUTHORIZED_OPERATION",
                "message": "Refresh token invalide",
                "field": None,
            },
        )
    sub = payload.get("sub")
    if sub is None:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "UNAUTHORIZED_OPERATION",
                "message": "Refresh token invalide",
                "field": None,
            },
        )
    access_token = create_access_token({"sub": sub})
    return {"access_token": access_token, "token_type": "bearer"}
