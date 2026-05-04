"""Schémas mouvements (créations futures + virement utilisateur MVP)."""

from datetime import datetime
from typing import List, Optional
from typing_extensions import Annotated
from uuid import UUID

from fastapi import Body
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.transaction import TransactionStatus, TransactionType


class AccountRead(BaseModel):
    """Lecture d'un compte bancaire (solde en FCFA)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    account_number: str
    account_type: str
    balance_fcfa: float
    currency: str
    created_at: datetime


class AccountList(BaseModel):
    """Pagination des comptes."""

    data: List[AccountRead]
    total: int


class TransactionCreate(BaseModel):
    """Payload générique pour de futurs endpoints mouvements (dépôt, retrait, etc.)."""

    from_account_id: Optional[UUID] = None
    to_account_id: Optional[UUID] = None
    amount_fcfa: float = Field(..., ge=100, description="Montant en FCFA (>= 100)")
    transaction_type: TransactionType
    description: Optional[str] = Field(default=None, max_length=512)

    @field_validator("amount_fcfa")
    @classmethod
    def two_decimals(cls, v: float) -> float:
        if round(v, 2) != v:
            raise ValueError("Utilisez au plus deux décimales pour le montant")
        return v


class VirementCreate(BaseModel):
    """Montant transféré en FCFA ; conversion et frais sont appliqués dans le contrôleur."""

    to_account_id: UUID
    amount_fcfa: float = Field(..., ge=100)
    description: Optional[str] = Field(default=None, max_length=512)

    @field_validator("amount_fcfa")
    @classmethod
    def two_decimals(cls, v: float) -> float:
        if round(v, 2) != v:
            raise ValueError("Utilisez au plus deux décimales pour le montant")
        return v


VirementAnnotated = Annotated[
    VirementCreate,
    Body(
        openapi_examples={
            "transfert": {
                "summary": "Transfert interne",
                "value": {
                    "to_account_id": "00000000-0000-4000-8000-000000000003",
                    "amount_fcfa": 1250.50,
                    "description": "Remboursement",
                },
            }
        }
    ),
]


class TransactionRead(BaseModel):
    """Projection publique après exécution (montants / frais en FCFA via propriétés ORM)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    reference: str
    amount_fcfa: float
    transaction_type: TransactionType
    status: TransactionStatus
    description: Optional[str]
    fee_fcfa: float
    created_at: datetime
    executed_at: Optional[datetime]


class TransactionList(BaseModel):
    data: List[TransactionRead]
    total: int
    skip: int
    limit: int
    has_more: bool
