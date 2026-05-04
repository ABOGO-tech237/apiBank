"""Modèle compte bancaire : solde exprimé en *centimes* (voir lecture ``balance_fcfa`` ).

``AccountStatus`` reflète blocage opérationnel (gel, clôture) distinct du statut utilisateur.
"""

from __future__ import annotations

import enum
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AccountType(str, enum.Enum):
    epargne = "epargne"
    courant = "courant"
    entreprise = "entreprise"


class AccountStatus(str, enum.Enum):
    active = "active"
    frozen = "frozen"
    closed = "closed"


_ACCOUNT_TYPE_VALUES = SAEnum(AccountType, name="account_type", native_enum=False, validate_strings=True)
_ACCOUNT_STATUS_VALUES = SAEnum(AccountStatus, name="account_status", native_enum=False, validate_strings=True)


class BankAccount(Base):
    """Compte rattache à un utilisateur ; numéro unique 14 positions (voir ``generate_account_number``)."""

    __tablename__ = "bank_accounts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    account_number: Mapped[str] = mapped_column(String(14), unique=True, nullable=False, index=True)
    account_type: Mapped[AccountType] = mapped_column(_ACCOUNT_TYPE_VALUES, nullable=False)
    balance_centimes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="XAF")
    status: Mapped[AccountStatus] = mapped_column(
        _ACCOUNT_STATUS_VALUES,
        default=AccountStatus.active,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="accounts")

    @property
    def balance_fcfa(self) -> float:
        """Conversion exposition API : divideur 100 ⇒ 1 FCFA représentée par 100 *centimes* stockés."""

        return self.balance_centimes / 100.0
