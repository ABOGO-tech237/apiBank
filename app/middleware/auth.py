"""Dépendances FastAPI : extraction JWT Bearer, chargement « User », garde « admin ».

Le schéma OAuth2 est exposé dans Swagger ; l’URL du token pointe sur « POST /api/v1/auth/login ».
"""

from typing_extensions import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.user import User, UserRole
from app.utils.security import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Charge l’utilisateur depuis le « sub » du JWT ; exige ``type=access``."""
    detail_401 = {
        "code": "UNAUTHORIZED_OPERATION",
        "message": "Token invalide ou expire",
        "field": None,
    }
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail=detail_401)
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail=detail_401)
    sub = payload.get("sub")
    if not sub:
        raise HTTPException(status_code=401, detail=detail_401)
    try:
        uid = UUID(sub)
    except ValueError as exc:
        raise HTTPException(
            status_code=401,
            detail=detail_401,
        ) from exc
    stmt = (
        select(User).options(selectinload(User.accounts)).where(User.id == uid)
    )
    res = await db.execute(stmt)
    user = res.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail=detail_401)
    return user


async def get_current_admin_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Comme « get_current_user », mais refuse tout rôle autre que « admin » (HTTP 403)."""
    if current_user.role != UserRole.admin:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "UNAUTHORIZED_OPERATION",
                "message": "Réservé aux administrateurs",
                "field": None,
            },
        )
    return current_user
