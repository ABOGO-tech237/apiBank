"""Agrégations administration (sans logique JWT — faite dans les routers)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import BankAccount
from app.models.transaction import Transaction
from app.models.user import User, UserStatus


async def get_dashboard_stats(db: AsyncSession) -> dict:
    """Retourne des compteurs / sommes en une passe SQL chacune (fenêtre « jour » UTC)."""

    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    total_users = await db.scalar(select(func.count()).select_from(User))
    active_users = await db.scalar(
        select(func.count()).select_from(User).where(User.status == UserStatus.active)
    )
    transactions_today = await db.scalar(
        select(func.count())
        .select_from(Transaction)
        .where(Transaction.created_at >= today_start)
        .where(Transaction.created_at < today_end)
    )
    volume_today = await db.scalar(
        select(func.coalesce(func.sum(Transaction.amount_centimes), 0))
        .select_from(Transaction)
        .where(Transaction.created_at >= today_start)
        .where(Transaction.created_at < today_end)
    )
    total_balance = await db.scalar(
        select(func.coalesce(func.sum(BankAccount.balance_centimes), 0)).select_from(
            BankAccount
        )
    )

    return {
        "total_users": int(total_users or 0),
        "active_users": int(active_users or 0),
        "transactions_today": int(transactions_today or 0),
        "volume_today_fcfa": int(volume_today or 0) / 100.0,
        "total_balance_fcfa": int(total_balance or 0) / 100.0,
    }
