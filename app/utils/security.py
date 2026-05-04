"""Utilitaires cryptographiques : hachage bcrypt, JWT (access / refresh), numéros de compte.

Convention montants :
- Les soldes sont en *centimes* stockés comme entiers (100 unités = 1 FCFA affichée).
Les frais de virement suivent la même échelle dans « transaction_controller ».
"""

import secrets
import string
import uuid
from datetime import datetime, timedelta, timezone
from uuid import UUID
from typing import Dict, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.account import BankAccount

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """Retourne le hash bcrypt du mot de passe (ne jamais persister en clair)."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Compare le mot de passe en clair au hash bcrypt stocké."""
    return pwd_context.verify(plain_password, hashed_password)


def decode_token(token: str) -> Optional[Dict]:
    """Décode un JWT HS256 ou retourne None si signature / expiration invalides."""
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        return None


def create_access_token(data: Dict, expires_delta: Optional[timedelta] = None) -> str:
    """Construit un jeton « access » avec claim ``type=access`` et ``sub`` = UUID utilisateur."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = int(expire.timestamp())
    to_encode["type"] = "access"
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(user_id: UUID) -> str:
    """Jeton longue durée ; validé dans « POST /api/v1/auth/refresh » (claim ``type=refresh``)."""
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": str(user_id),
        "exp": int(expire.timestamp()),
        "type": "refresh",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def _ten_digit_numeric_suffix() -> str:
    """Construit 10 caractères numériques à partir du timestamp ms et de l’UUID (chiffres seulement)."""
    stamp = str(int(datetime.now(timezone.utc).timestamp() * 1000))
    tail = uuid.uuid4().hex
    chars = "".join(c for c in (stamp + tail) if c.isdigit())
    if len(chars) < 10:
        chars += "".join(secrets.choice(string.digits) for _ in range(16))
    return chars[:10]


async def generate_account_number(db: AsyncSession) -> str:
    """Génère un numéro unique 14 caractères : CM + 2 chiffres aléatoires + 10 chiffres.

    Boucle sur collision éventuelle (contrainte d’unicité en base).
    """
    for _ in range(50):
        candidate = (
            "CM"
            + f"{secrets.randbelow(100):02d}"
            + _ten_digit_numeric_suffix()
        )
        if len(candidate) != 14:
            continue
        res = await db.execute(select(BankAccount.id).where(BankAccount.account_number == candidate))
        if res.scalar_one_or_none() is None:
            return candidate
    msg = "Impossible de generer un numero de compte unique"
    raise RuntimeError(msg)
