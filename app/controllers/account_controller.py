"""Lecture simple des comptes bancaires (pas de mouvements ici)."""

from typing import List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import BankAccount


async def list_accounts_for_user(db: AsyncSession, user_id: UUID) -> List[BankAccount]:
    """Retourne tous les ``BankAccount`` liés au couple (user_id FK)."""

    stmt = select(BankAccount).where(BankAccount.user_id == user_id)
    rows = await db.scalars(stmt)
    return list(rows.all())
