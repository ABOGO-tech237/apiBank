"""Initialisation optionnelle d’un compte administrateur au premier démarrage.

Activé uniquement si « ADMIN_BOOTSTRAP_EMAIL » et « ADMIN_BOOTSTRAP_PASSWORD » sont renseignés.
Ne remplace pas un vrai provisioning : changer les identifiants après le premier login.
"""

import logging

from sqlalchemy import func, select

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.user import User, UserRole, UserStatus
from app.utils.security import hash_password

logger = logging.getLogger(__name__)


async def ensure_dev_admin() -> None:
    """Crée un utilisateur « admin » actif lorsqu’il n’existe pas encore cet e-mail."""
    if not settings.ADMIN_BOOTSTRAP_EMAIL or not settings.ADMIN_BOOTSTRAP_PASSWORD:
        return

    email = settings.ADMIN_BOOTSTRAP_EMAIL
    pwd = settings.ADMIN_BOOTSTRAP_PASSWORD

    async with AsyncSessionLocal() as session:
        async with session.begin():
            stmt = select(func.count()).select_from(User).where(User.email == str(email))
            res = await session.execute(stmt)
            if res.scalar_one() != 0:
                return

            phone = settings.ADMIN_BOOTSTRAP_PHONE or "+237650000099"
            full_name = settings.ADMIN_BOOTSTRAP_FULL_NAME or "Admin APIBank"

            user = User(
                email=str(email),
                phone=phone,
                full_name=full_name,
                hashed_password=hash_password(str(pwd)),
                role=UserRole.admin,
                status=UserStatus.active,
                is_email_verified=True,
                is_phone_verified=True,
            )
            session.add(user)
    logger.warning(
        "Administrateur initialisé via ADMIN_BOOTSTRAP_* — changez ce compte après vérification."
    )
