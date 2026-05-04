"""Règles métier mouvements (virement interne).

Unités stockées :
- montants **FCFA entrée API** convertis par ``_fcfa_to_centimes`` (×100 comme ailleurs) ;
- frais ``_compute_fee_centimes`` bornés entre 100 et 5000 FCFA (exposés comme min/max en *centimes*).
Verrouillage des deux lignes « bank_accounts » par ordre d'UUID systématique pour limiter les interblocages.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import AccountStatus, BankAccount
from app.models.transaction import Transaction, TransactionStatus, TransactionType
from app.models.user import User
from app.schemas.transaction import VirementCreate

# Plafond métier exprimé en FCFA ; comparé après conversion ×100 (« centimes » stockés ).
MAX_VIREMENT_FCFA = 2_000_000


def _fcfa_to_centimes(fcfa: float) -> int:
    """Convertit une saisie FCFA utilisateur vers l'entier persisté (+ arrondi entier au centième)."""
    return int(round(fcfa * 100))


def _compute_fee_centimes(amount_centimes: int) -> int:
    """Commission 0,5 % clampée entre 10_000 et 500_000 *centimes* (= 100 et 5000 FCFA)."""
    amount_fcfa = amount_centimes / 100.0
    fee_fcfa = amount_fcfa * 0.005
    fee = int(round(fee_fcfa * 100))
    return max(10_000, min(500_000, fee))


def _txn_reference(now: Optional[datetime] = None) -> str:
    """Référence unique ``TXN-YYYYMMDD-ABC123`` destinée audit / reconciliation."""
    ts = datetime.now(timezone.utc) if now is None else now
    d = ts.strftime("%Y%m%d")
    return f"TXN-{d}-{uuid4().hex[:6].upper()}"


async def virement(
    db: AsyncSession,
    current_user: User,
    from_account_id: UUID,
    data: VirementCreate,
) -> Transaction:
    """Exécute un virement intra-banque :

    ordre déterministe de verrous sur deux comptes, contrôle propriétaire (« from » =
    utilisateur JWT), mise à jour des soldes + écriture unique ``Transaction``.
    """
    if from_account_id == data.to_account_id:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_AMOUNT",
                "message": "Les comptes source et destinataires doivent etre distincts",
                "field": "to_account_id",
            },
        )

    amount_centimes = _fcfa_to_centimes(data.amount_fcfa)
    if amount_centimes > MAX_VIREMENT_FCFA * 100:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "INVALID_AMOUNT",
                "message": f"Montant maximal par virement: {MAX_VIREMENT_FCFA} FCFA",
                "field": "amount_fcfa",
            },
        )

    fee_centimes = _compute_fee_centimes(amount_centimes)
    debit_total = amount_centimes + fee_centimes

    # Toujours verrouiller le plus petit UUID en premier ⇒ ordre commun entre transferts concurrents A→B et B→A
    first_id, second_id = sorted(
        (from_account_id, data.to_account_id),
        key=lambda u: str(u),
    )

    ref = _txn_reference()

    async with db.begin():
        r1 = await db.execute(select(BankAccount).where(BankAccount.id == first_id).with_for_update())
        locked_first = r1.scalar_one_or_none()
        r2 = await db.execute(select(BankAccount).where(BankAccount.id == second_id).with_for_update())
        locked_second = r2.scalar_one_or_none()
        if locked_first is None or locked_second is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "USER_NOT_FOUND",
                    "message": "Compte introuvable",
                    "field": "account_id",
                },
            )

        from_acc = (
            locked_first
            if locked_first.id == from_account_id
            else locked_second
        )
        to_acc = (
            locked_second
            if locked_first.id == from_account_id
            else locked_first
        )

        if from_acc.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "UNAUTHORIZED_OPERATION",
                    "message": "Vous ne possedez pas le compte emetteur",
                    "field": "from_account_id",
                },
            )

        if from_acc.status != AccountStatus.active:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "ACCOUNT_SUSPENDED",
                    "message": "Le compte emetteur n'est pas actif",
                    "field": "from_account_id",
                },
            )
        if to_acc.status != AccountStatus.active:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "ACCOUNT_SUSPENDED",
                    "message": "Le compte destinataire n'est pas actif",
                    "field": "to_account_id",
                },
            )

        if from_acc.balance_centimes < debit_total:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "INSUFFICIENT_FUNDS",
                    "message": "Solde insuffisant pour ce virement et les frais",
                    "field": "amount_fcfa",
                },
            )

        from_acc.balance_centimes -= debit_total
        to_acc.balance_centimes += amount_centimes

        tx = Transaction(
            reference=ref,
            from_account_id=from_account_id,
            to_account_id=data.to_account_id,
            amount_centimes=amount_centimes,
            fee_centimes=fee_centimes,
            transaction_type=TransactionType.virement,
            status=TransactionStatus.completed,
            description=data.description,
            executed_at=datetime.now(UTC),
        )
        db.add(tx)

    refreshed = await db.execute(select(Transaction).where(Transaction.reference == ref))
    return refreshed.scalar_one()
