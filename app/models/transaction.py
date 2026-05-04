"""Mouvements monétaires : FK optionnelles pour dépots externes éventuellement hors MVP.

``amount_centimes`` / ``fee_centimes`` suivent la même échelle que ``BankAccount.balance_centimes``.
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TransactionType(str, enum.Enum):
    depot = "depot"
    retrait = "retrait"
    virement = "virement"
    frais = "frais"


class TransactionStatus(str, enum.Enum):
    pending = "pending"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


_TX_TYPE_VALUES = SAEnum(
    TransactionType, name="transaction_type", native_enum=False, validate_strings=True
)
_TX_STATUS_VALUES = SAEnum(
    TransactionStatus,
    name="transaction_status_enum",
    native_enum=False,
    validate_strings=True,
)


class Transaction(Base):
    """Ligne mouvement interne avec référence unique (« TXN-… » audit )."""

    __tablename__ = "transactions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    reference: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)

    from_account_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("bank_accounts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    to_account_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("bank_accounts.id", ondelete="SET NULL"), nullable=True, index=True
    )

    amount_centimes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    transaction_type: Mapped[TransactionType] = mapped_column(_TX_TYPE_VALUES, nullable=False)
    status: Mapped[TransactionStatus] = mapped_column(
        _TX_STATUS_VALUES,
        default=TransactionStatus.pending,
        nullable=False,
    )

    description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    fee_centimes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    @property
    def amount_fcfa(self) -> float:
        """Expose le montant principal en unités utilisateur (« FCFA » )."""

        return self.amount_centimes / 100.0

    @property
    def fee_fcfa(self) -> float:
        """Commission associée (« frais inclus » lors du débit total côté virement )."""

        return self.fee_centimes / 100.0
