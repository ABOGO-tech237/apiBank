"""Schémas Pydantic v2 utilisateurs — entrées / sorties API.

Conventions projet :
- aucun champ ``hashed_password`` dans les lectures ;
- ``UserRead`` est la façade publique (ORM via ``from_attributes``).
"""

from datetime import datetime
from typing import List, Optional
from typing_extensions import Annotated
from uuid import UUID

from fastapi import Body
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.user import UserRole, UserStatus

_PHONE_REGEX = r"^\+237[0-9]{9}$"


class UserCreate(BaseModel):
    """Corps POST ``/api/v1/users`` (inscription ouverte sans JWT administrateur)."""

    email: EmailStr
    phone: str = Field(..., description="Téléphone camerounais strict : +237 + 9 chiffres.")
    full_name: str = Field(..., max_length=255)
    password: str = Field(..., min_length=8)
    national_id: Optional[str] = Field(default=None, max_length=64)

    @field_validator("phone")
    @classmethod
    def phone_cm(cls, v: str) -> str:
        import re

        if not re.match(_PHONE_REGEX, v):
            raise ValueError("Le telephone doit etre au format +237XXXXXXXXX")
        return v


UserCreateAnnotated = Annotated[
    UserCreate,
    Body(
        openapi_examples={
            "client_standard": {
                "summary": "Client particulier",
                "value": {
                    "email": "client@example.cm",
                    "phone": "+237670000001",
                    "full_name": "Jean Meba",
                    "password": "Secretpass1",
                    "national_id": "123456789",
                },
            },
            "sans_national_id": {
                "summary": "Sans CNI",
                "value": {
                    "email": "autre@example.cm",
                    "phone": "+237670000002",
                    "full_name": "Alice Ngo",
                    "password": "Secretpass2",
                    "national_id": None,
                },
            },
        }
    ),
]


class UserRead(BaseModel):
    """Vue publique d’un utilisateur (sans données sensibles ni comptes — voir autres routes)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    phone: str
    full_name: str
    role: UserRole
    status: UserStatus
    is_email_verified: bool
    created_at: datetime


class UserUpdate(BaseModel):
    """Mise à jour partielle : seuls les champs envoyés sont appliqués côté contrôleur."""

    full_name: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None)

    @field_validator("phone")
    @classmethod
    def phone_cm(cls, v: Optional[str]) -> Optional[str]:
        import re

        if v is None:
            return v
        if not re.match(_PHONE_REGEX, v):
            raise ValueError("Le telephone doit etre au format +237XXXXXXXXX")
        return v


class UserList(BaseModel):
    """Pagination canonique projet : données + total + fanêtre courante."""

    data: List[UserRead]
    total: int
    skip: int
    limit: int
    has_more: bool


class SuspendPayload(BaseModel):
    """Raison facultative métier mais obligatoire côté API pour tracer la suspension."""

    reason: str = Field(..., max_length=500)


SuspendAnnotated = Annotated[
    SuspendPayload,
    Body(
        openapi_examples={
            "defaut": {
                "summary": "Suspension",
                "value": {"reason": "Verification KYC incomplete"},
            },
        },
    ),
]
