"""Modèle utilisateur PostgreSQL (+ rôles / statuts ).

Une relation ``accounts`` permet de précharger les ``BankAccount`` associés (voir ``selectinload``).
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserRole(str, enum.Enum):
    """Rôle applicatif (« admin » peut lister l'ensemble des utilisateurs )."""

    client = "client"
    admin = "admin"
    agent = "agent"


class UserStatus(str, enum.Enum):
    """Statut relationnel (« pending » après inscription ; « suspended » en cas de blocage métier )."""

    active = "active"
    suspended = "suspended"
    pending = "pending"
    closed = "closed"


_USER_ROLE_VALUES = SAEnum(UserRole, name="user_role", native_enum=False, validate_strings=True)
_USER_STATUS_VALUES = SAEnum(UserStatus, name="user_status", native_enum=False, validate_strings=True)


class User(Base):
    """Entité cliente ; aucun champ secret n'est sérialisé via ``UserRead``."""

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    role: Mapped[UserRole] = mapped_column(_USER_ROLE_VALUES, default=UserRole.client, nullable=False)
    status: Mapped[UserStatus] = mapped_column(
        _USER_STATUS_VALUES,
        default=UserStatus.pending,
        nullable=False,
    )

    is_email_verified: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_phone_verified: Mapped[bool] = mapped_column(default=False, nullable=False)
    national_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    accounts: Mapped[List["BankAccount"]] = relationship(
        "BankAccount",
        back_populates="user",
        lazy="selectin",
    )
