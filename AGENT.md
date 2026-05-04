# AGENT.md - APIBank
# Cursor Agent Prompts | Aurora IT Corporation
# Utilise ces prompts directement dans Cursor Agent (Cmd+I)

---

## AGENT 1 - SETUP INITIAL DU PROJET

```
Initialise le projet APIBank avec FastAPI.

Cree la structure complete :
- app/main.py avec FastAPI, CORS, lifespan, routers inclus
- app/database.py avec Neon async engine (postgresql+asyncpg, ssl=require, pool_pre_ping=True)
- app/config.py avec pydantic-settings (DATABASE_URL, SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES)
- requirements.txt sans installer avec : fastapi, uvicorn[standard], sqlalchemy[asyncio], asyncpg, alembic,
  pydantic-settings, passlib[bcrypt], python-jose[cryptography], python-multipart
- .env.example avec toutes les variables necessaires
- render.yaml avec build command, start command et health check /health
- Makefile avec : run, migrate, test, lint

Swagger config dans main.py :
- title="APIBank", version="1.0.0"
- description avec les grandes fonctionnalites
- docs_url="/docs", redoc_url="/redoc"
- contact Aurora IT Corporation

Ne cree pas encore les models ni les routes. Seulement le socle.
```

---

## AGENT 2 - MODELS SQLALCHEMY

```
Cree les models SQLAlchemy 2.0 async dans app/models/ pour APIBank.

app/models/user.py :
- User avec : id (UUID), email (unique), phone (unique, +237), full_name,
  hashed_password, role (Enum: client/admin/agent), status (Enum: active/suspended/pending/closed),
  is_email_verified (bool), is_phone_verified (bool), national_id (nullable),
  created_at (DateTime, server_default), updated_at (DateTime, onupdate)
- Utiliser Mapped[type] et mapped_column (style SQLAlchemy 2.0)
- Index sur email et phone

app/models/account.py :
- BankAccount avec : id (UUID), user_id (FK users), account_number (unique, 14 chars),
  account_type (Enum: epargne/courant/entreprise), balance_centimes (BigInteger, default 0),
  currency (default "XAF"), status (Enum: active/frozen/closed),
  created_at, updated_at
- Relation back_populates vers User

app/models/transaction.py :
- Transaction avec : id (UUID), reference (unique, format TXN-YYYYMMDD-XXXXXX),
  from_account_id (FK nullable), to_account_id (FK nullable),
  amount_centimes (BigInteger, > 0), transaction_type (Enum: depot/retrait/virement/frais),
  status (Enum: pending/completed/failed/cancelled),
  description (nullable), fee_centimes (default 0),
  created_at, executed_at (nullable)

Ajoute les imports dans app/models/__init__.py.
Importe tous les models dans database.py pour que Alembic les detecte.
```

---

## AGENT 3 - SCHEMAS PYDANTIC

```
Cree les schemas Pydantic v2 dans app/schemas/ pour APIBank.

app/schemas/user.py :
- UserCreate : email, phone (+237 validation regex), full_name, password (min 8 chars), national_id (optional)
- UserRead : id, email, phone, full_name, role, status, is_email_verified, created_at
  + model_config = ConfigDict(from_attributes=True)
  + JAMAIS hashed_password
- UserUpdate : full_name (optional), phone (optional), national_id (optional)
- UserList : data: list[UserRead], total: int, skip: int, limit: int, has_more: bool
- UserAdminView : tous les champs sauf password, inclut updated_at et is_phone_verified

app/schemas/account.py :
- AccountCreate : user_id, account_type
- AccountRead : id, account_number, account_type, balance_fcfa (computed: balance_centimes/100),
  currency, status, created_at
- AccountList : data, total, skip, limit, has_more

app/schemas/transaction.py :
- TransactionCreate : from_account_id (optional), to_account_id (optional),
  amount_fcfa (float -> converti en centimes dans le controller), transaction_type, description
- TransactionRead : id, reference, amount_fcfa, transaction_type, status, description,
  fee_fcfa, created_at, executed_at
- TransactionList : data, total, skip, limit, has_more

Valider que amount_fcfa >= 100 FCFA dans TransactionCreate.
```

---

## AGENT 4 - CONTROLLER UTILISATEURS

```
Cree app/controllers/user_controller.py pour APIBank.

Fonctions async a implementer (toutes prennent db: AsyncSession) :

async def create_user(db, data: UserCreate) -> User
- Verifier unicite email ET phone (lever DUPLICATE_EMAIL / DUPLICATE_PHONE)
- Hasher le mot de passe avec bcrypt
- Creer l'utilisateur avec status=PENDING
- Creer automatiquement un compte courant par defaut
- Retourner l'utilisateur cree

async def get_user_by_id(db, user_id: UUID) -> User
- Charger avec selectinload des accounts
- Lever USER_NOT_FOUND si absent

async def get_user_by_email(db, email: str) -> User | None

async def get_all_users(db, skip: int, limit: int, role: UserRole | None, status: UserStatus | None) -> tuple[list[User], int]
- Filtres optionnels sur role et status
- Retourner (users, total_count)

async def update_user(db, user_id: UUID, data: UserUpdate) -> User
- Appliquer seulement les champs non-None
- Lever USER_NOT_FOUND si absent

async def suspend_user(db, user_id: UUID, reason: str) -> User
- Changer status a SUSPENDED
- Logger l'operation avec timestamp et reason

async def activate_user(db, user_id: UUID) -> User

Format des erreurs HTTPException :
{
  "code": "USER_NOT_FOUND",
  "message": "...",
  "field": "user_id"
}
```

---

## AGENT 5 - ROUTER UTILISATEURS + SWAGGER

```
Cree app/routers/users.py pour APIBank.

Router : prefix="/api/v1/users", tags=["Utilisateurs"]

Endpoints a implementer :

POST /api/v1/users
- summary="Creer un utilisateur"
- body: UserCreate
- response: UserRead, status_code=201
- responses: {400: "Email/Phone deja utilise", 422: "Validation error"}
- Appelle user_controller.create_user

GET /api/v1/users
- summary="Lister les utilisateurs"
- query params: skip=0, limit=20, role=None, status=None
- response: UserList, status_code=200
- Protection JWT admin requise (Depends(get_current_admin_user))

GET /api/v1/users/{user_id}
- summary="Detail d'un utilisateur"
- path param: user_id (UUID)
- response: UserRead
- responses: {404: "Utilisateur introuvable"}

PUT /api/v1/users/{user_id}
- summary="Modifier un utilisateur"
- body: UserUpdate
- response: UserRead
- Protection JWT : seulement le proprietaire ou admin

POST /api/v1/users/{user_id}/suspend
- summary="Suspendre un utilisateur"
- body: {"reason": str}
- response: UserRead
- Admin seulement

POST /api/v1/users/{user_id}/activate
- summary="Activer un utilisateur"
- Admin seulement

Chaque endpoint doit avoir summary, description et responses documentes pour Swagger.
```

---

## AGENT 6 - SECURITE JWT

```
Cree app/utils/security.py et app/middleware/auth.py pour APIBank.

app/utils/security.py :
- hash_password(password: str) -> str  [bcrypt]
- verify_password(plain: str, hashed: str) -> bool
- create_access_token(data: dict, expires_delta: timedelta | None) -> str
- create_refresh_token(user_id: UUID) -> str
- decode_token(token: str) -> dict | None

app/middleware/auth.py :
- get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: AsyncSession) -> User
  charger l'user depuis le token JWT, lever 401 si invalide/expire
- get_current_admin_user(current_user: Annotated[User, Depends(get_current_user)]) -> User
  lever 403 si role != admin

Route login dans app/routers/auth.py :
POST /api/v1/auth/login
- body: OAuth2PasswordRequestForm
- Verifier email + password
- Retourner {"access_token": str, "refresh_token": str, "token_type": "bearer", "user": UserRead}

POST /api/v1/auth/refresh
- body: {"refresh_token": str}
- Retourner un nouvel access_token

Documenter dans Swagger avec securitySchemes OAuth2PasswordBearer.
```

---

## AGENT 7 - CONTROLLER TRANSACTIONS

```
Cree app/controllers/transaction_controller.py pour APIBank.

Fonctions async :

async def depot(db, account_id: UUID, amount_fcfa: float, description: str) -> Transaction
- Convertir amount_fcfa en centimes
- Valider montant >= 100 FCFA
- Verifier que le compte existe et est ACTIVE
- Incrementer le solde du compte
- Creer la transaction avec status=COMPLETED, reference unique
- Tout dans un bloc atomique (async with db.begin())

async def retrait(db, account_id: UUID, amount_fcfa: float, description: str) -> Transaction
- Meme validations que depot
- Verifier solde suffisant -> lever INSUFFICIENT_FUNDS si insuffisant
- Verifier plafond journalier 500 000 FCFA
- Decrementer le solde
- Atomique

async def virement(db, from_account_id: UUID, to_account_id: UUID, amount_fcfa: float, description: str) -> Transaction
- Valider les deux comptes (actifs)
- Verifier solde suffisant
- Verifier plafond virement 2 000 000 FCFA
- Calculer frais (0.5% du montant, min 100 FCFA, max 5000 FCFA)
- Debiter from_account (montant + frais)
- Crediter to_account (montant seulement)
- Creer UNE transaction avec fee_centimes
- TOUT dans un seul bloc atomique - si une operation echoue, tout rollback

async def get_account_transactions(db, account_id: UUID, skip: int, limit: int) -> tuple[list[Transaction], int]

Generateur de reference : f"TXN-{date}-{uuid4().hex[:6].upper()}"
```

---

## AGENT 8 - MIGRATIONS ALEMBIC

```
Configure Alembic pour APIBank avec Neon PostgreSQL.

1. Initialise alembic : alembic init alembic

2. Modifie alembic/env.py :
- Importer Base depuis app.database
- Importer tous les models (app.models.user, app.models.account, app.models.transaction)
- Configurer target_metadata = Base.metadata
- Utiliser DATABASE_URL depuis os.environ (pas depuis alembic.ini)
- Configurer le mode async avec run_async_migrations()

3. Modifie alembic.ini :
- sqlalchemy.url = REMPLACE PAR ENV VAR (laisser vide, gere dans env.py)

4. Genere la premiere migration :
alembic revision --autogenerate -m "create_initial_tables"

5. Verifie que la migration cree bien les tables : users, bank_accounts, transactions
avec tous les index, contraintes et enums.

6. Ajoute dans render.yaml build command :
pip install -r requirements.txt && alembic upgrade head
```

---

## AGENT 9 - INTERFACE ADMIN

```
Cree app/routers/admin.py pour APIBank.

Router : prefix="/api/v1/admin", tags=["Administration"]
Toutes les routes : Depends(get_current_admin_user)

GET /api/v1/admin/dashboard
- Retourner stats globales :
  total_users, active_users, suspended_users,
  total_accounts, total_balance_fcfa,
  transactions_today, volume_today_fcfa,
  transactions_this_month, volume_month_fcfa

GET /api/v1/admin/users
- Liste complete avec filtres : role, status, date_from, date_to, search (email/phone/name)
- Pagination complete
- Trie par created_at DESC par defaut

GET /api/v1/admin/transactions
- Toutes les transactions systeme
- Filtres : type, status, date_from, date_to, account_id, min_amount, max_amount

POST /api/v1/admin/users/{user_id}/force-activate
- Activer manuellement un compte
- Logger qui a fait l'action (admin_id)

POST /api/v1/admin/accounts/{account_id}/freeze
- Geler un compte
- body: {"reason": str}

GET /api/v1/admin/audit-log
- Historique de toutes les actions admin avec admin_id, action, target, timestamp

Bien documenter chaque route pour Swagger avec les permissions requises.
```

---

## AGENT 10 - TESTS ET DEPLOIEMENT

```
Finalise le deploiement de APIBank sur Render.

1. Cree render.yaml :
services:
  - type: web
    name: apibank
    env: python
    buildCommand: pip install -r requirements.txt && alembic upgrade head
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
    healthCheckPath: /health
    envVars:
      - key: DATABASE_URL
        sync: false
      - key: SECRET_KEY
        generateValue: true
      - key: ENVIRONMENT
        value: production

2. Cree tests/test_users.py avec pytest + httpx AsyncClient :
- test_create_user_success
- test_create_user_duplicate_email
- test_create_user_duplicate_phone
- test_get_user_by_id
- test_get_user_not_found
- test_list_users_pagination
- test_suspend_user

3. Cree un Makefile :
run:    uvicorn app.main:app --reload
test:   pytest tests/ -v
migrate: alembic upgrade head
lint:   ruff check app/

4. Verifie que /docs est accessible avec tous les endpoints documentes.
5. Verifie que /health retourne 200.
```