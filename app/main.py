"""Point d’entrée FastAPI : routers, middlewares (CORS, timing, SlowAPI), cycle de vie.

En production (« ENVIRONMENT=production »), la doc interactive (/docs, /redoc) est désactivée.
Les écritures en base se font dans les contrôleurs via « async with session.begin() » ;
la dépendance « get_db » ne commit pas automatiquement.
"""

import logging
from typing import Dict
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.database import dispose_engine
from app.middleware.rate_limit import limiter
from app.middleware.timing import RequestTimingMiddleware
from app.routers import accounts, admin, auth, transactions, users
from app.utils.bootstrap import ensure_dev_admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Démarrage : seed admin optionnel. Arrêt : fermeture propre du pool SQLAlchemy."""
    try:
        await ensure_dev_admin()
    except Exception as exc:  # pragma: no cover — démarrage possible sans Postgres local
        logging.getLogger(__name__).warning(
            "Bootstrap administrateur impossible (base inaccessible ?): %s",
            exc,
        )
    yield
    await dispose_engine()


_is_prod = settings.ENVIRONMENT == "production"


OPENAPI_TAGS = [
    {"name": "Utilisateurs", "description": "Création, consultation et administration des profils clients."},
    {"name": "Authentification", "description": "OAuth2 Password (Swagger) avec jetons JWT access + refresh."},
    {"name": "Transactions", "description": "Virements internes atomiques (verrouillage des soldes)."},
    {"name": "Administration", "description": "Synthèses réservées aux comptes **admin** uniquement."},
    {"name": "Comptes", "description": "Lecture du portefeuille de comptes rattaches au titulaire du JWT."},
    {"name": "Systeme", "description": "Diagnostics et santé du service sans authentification."},
]

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "API REST bancaire (démonstration Aurora IT Corporation) : "
        "**inscription** avec compte courant automatique, **JWT** (access + refresh), "
        "**virements atomiques** entre comptes (verrouillage `SELECT FOR UPDATE`), "
        "**tableau de bord admin**. "
        "Montants persistés en *centimes* (1 FCFA = 100 unités stockées ; exposés en FCFA dans les schémas)."
    ),
    version="1.0.0",
    contact={"name": "Aurora IT Corporation"},
    docs_url="/docs" if not _is_prod else None,
    redoc_url="/redoc" if not _is_prod else None,
    lifespan=lifespan,
    openapi_tags=OPENAPI_TAGS,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(RequestTimingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(admin.router)
app.include_router(accounts.router)


@app.get(
    "/health",
    tags=["Systeme"],
    summary="État du service",
    description="Sonde utilisée par Render (ou tout orchestrateur). Ne touche pas à la base.",
)
async def health() -> Dict[str, str]:
    return {"status": "ok", "environment": settings.ENVIRONMENT}
