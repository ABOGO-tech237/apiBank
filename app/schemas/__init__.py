"""Agrège les schémas Pydantic les plus utilisés (« from app.schemas import UserRead »)."""

from app.schemas.account import AccountList, AccountRead
from app.schemas.transaction import (
    TransactionCreate,
    TransactionList,
    TransactionRead,
    VirementAnnotated,
    VirementCreate,
)
from app.schemas.user import UserCreate, UserList, UserRead, UserUpdate

__all__ = [
    "AccountList",
    "AccountRead",
    "TransactionCreate",
    "TransactionList",
    "TransactionRead",
    "UserCreate",
    "UserList",
    "UserRead",
    "UserUpdate",
    "VirementAnnotated",
    "VirementCreate",
]