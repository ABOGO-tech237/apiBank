"""Logique métier utilisateurs (SQLAlchemy 2.0 async).

Toutes les modifications persistantes s’effectuent dans un bloc transactionnel explicite
« async with db.begin() », conformément aux règles du projet (.cursor/rules).
Les erreurs HTTP renvoient le détail normalisé { code, message, field }.
"""

import logging
from datetime import datetime, timezone
from uuid import UUID
from typing import List, Optional, Tuple

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.account import AccountStatus, AccountType, BankAccount
from app.models.user import User, UserRole, UserStatus
from app.schemas.user import UserCreate, UserUpdate
from app.utils.security import generate_account_number, hash_password

logger = logging.getLogger(__name__)


async def create_user(db: AsyncSession, data: UserCreate) -> User:
    """Crée un client avec statut « pending », compte « courant » et numéro unique."""
    async with db.begin():
        dup_email = await db.execute(select(User.id).where(User.email == str(data.email)))
        if dup_email.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "DUPLICATE_EMAIL",
                    "message": "Cette adresse e-mail est deja utilisee",
                    "field": "email",
                },
            )
        dup_phone = await db.execute(select(User.id).where(User.phone == data.phone))
        if dup_phone.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "DUPLICATE_PHONE",
                    "message": "Ce numero de telephone est deja utilise",
                    "field": "phone",
                },
            )

        user = User(
            email=str(data.email),
            phone=data.phone,
            full_name=data.full_name,
            hashed_password=hash_password(data.password),
            role=UserRole.client,
            status=UserStatus.pending,
            national_id=data.national_id,
        )
        db.add(user)
        await db.flush()

        num = await generate_account_number(db)
        account = BankAccount(
            user_id=user.id,
            account_number=num,
            account_type=AccountType.courant,
            balance_centimes=0,
            status=AccountStatus.active,
        )
        db.add(account)

    stmt = (
        select(User).options(selectinload(User.accounts)).where(User.id == user.id)
    )
    refreshed = await db.execute(stmt)
    return refreshed.scalar_one()


async def get_user_by_id(db: AsyncSession, user_id: UUID) -> User:
    """Charge un utilisateur par identifiant (comptes en « selectinload » pour les réponses riches)."""
    stmt = select(User).options(selectinload(User.accounts)).where(User.id == user_id)
    res = await db.execute(stmt)
    row = res.scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "USER_NOT_FOUND",
                "message": "Utilisateur introuvable",
                "field": "user_id",
            },
        )
    return row


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    """Utilisé au login (« username » OAuth2 == e-mail )."""
    stmt = select(User).where(User.email == email)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


async def get_all_users(
    db: AsyncSession,
    skip: int,
    limit: int,
    role: Optional[UserRole],
    status: Optional[UserStatus],
) -> Tuple[List[User], int]:
    """Liste paginée + total brut pour construire ``UserList`` côté route."""
    stmt = select(User).options(selectinload(User.accounts))
    count_stmt = select(func.count()).select_from(User)

    if role is not None:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)
    if status is not None:
        stmt = stmt.where(User.status == status)
        count_stmt = count_stmt.where(User.status == status)

    stmt = stmt.order_by(User.created_at.desc()).offset(skip).limit(limit)
    cnt = await db.scalar(count_stmt)
    total = int(cnt or 0)

    rows = await db.scalars(stmt)
    return list(rows.unique().all()), total


async def update_user(db: AsyncSession, user_id: UUID, data: UserUpdate) -> User:
    """Met à jour nom / téléphone ; contrôle anti-doublon sur le téléphone."""
    payload = data.model_dump(exclude_unset=True)
    async with db.begin():
        stmt = select(User).where(User.id == user_id).with_for_update()
        res = await db.execute(stmt)
        user = res.scalar_one_or_none()
        if user is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "USER_NOT_FOUND",
                    "message": "Utilisateur introuvable",
                    "field": "user_id",
                },
            )

        new_phone = payload.get("phone")
        if new_phone is not None and new_phone != user.phone:
            dup = await db.execute(
                select(User.id).where(User.phone == new_phone, User.id != user.id)
            )
            if dup.scalar_one_or_none() is not None:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "code": "DUPLICATE_PHONE",
                        "message": "Ce numero de telephone est deja utilise",
                        "field": "phone",
                    },
                )
            user.phone = new_phone

        if payload.get("full_name") is not None:
            user.full_name = payload["full_name"]
        user.updated_at = datetime.now(timezone.utc)

    res2 = await db.execute(select(User).options(selectinload(User.accounts)).where(User.id == user_id))
    return res2.scalar_one()


async def suspend_user(db: AsyncSession, user_id: UUID, reason: str) -> User:
    """Passe le statut à « suspended » et journalise la raison (audit léger)."""
    async with db.begin():
        stmt = select(User).where(User.id == user_id).with_for_update()
        res = await db.execute(stmt)
        user = res.scalar_one_or_none()
        if user is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "USER_NOT_FOUND",
                    "message": "Utilisateur introuvable",
                    "field": "user_id",
                },
            )
        user.status = UserStatus.suspended
        user.updated_at = datetime.now(timezone.utc)
        logger.warning("User %s suspendu: %s", user.id, reason)

    refreshed = await db.execute(
        select(User).options(selectinload(User.accounts)).where(User.id == user_id)
    )
    return refreshed.scalar_one()


async def activate_user(db: AsyncSession, user_id: UUID) -> User:
    """Réactive un compte précédemment suspendu (« active »)."""
    async with db.begin():
        stmt = select(User).where(User.id == user_id).with_for_update()
        res = await db.execute(stmt)
        user = res.scalar_one_or_none()
        if user is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "USER_NOT_FOUND",
                    "message": "Utilisateur introuvable",
                    "field": "user_id",
                },
            )
        user.status = UserStatus.active
        user.updated_at = datetime.now(timezone.utc)

    refreshed = await db.execute(
        select(User).options(selectinload(User.accounts)).where(User.id == user_id)
    )
    return refreshed.scalar_one()
