# APIBank — API REST Bancaire

Une API REST bancaire complète avec authentification JWT, virements atomiques, et tableau de bord administrateur. Déploiement automatisé sur Render.

**Stack:** FastAPI (Python 3.11+) • PostgreSQL • SQLAlchemy ORM • JWT • Rate Limiting (slowapi)

---

## 🎯 Caractéristiques Principales

- ✅ **Inscription utilisateur** avec courtage automatique d'un compte courant
- ✅ **Authentification JWT** (access + refresh tokens) via OAuth2 password flow
- ✅ **Virements atomiques** entre comptes avec verrouillage de solde (`SELECT FOR UPDATE`)
- ✅ **Tableau de bord administrateur** avec synthèses en temps réel
- ✅ **Rate limiting** pour éviter les abus (SlowAPI)
- ✅ **CORS configurable** pour des frontends multiples
- ✅ **Migrations versionnées** via Alembic
- ✅ **Montants persistés en centimes** (1 FCFA = 100 unités en base)

---

## 📋 Prérequis

- **Python** 3.11 ou supérieur
- **PostgreSQL** 15+ (ou **Neon** / **Render** en ligne)
- **pip** (virtualenv recommandé)

---

## 🚀 Installation Rapide

### 1. Cloner le dépôt

```bash
git clone <repo-url>
cd APIBank
```

### 2. Créer un environnement virtuel

```bash
python3 -m venv venv
source venv/bin/activate  # macOS / Linux
# ou
venv\Scripts\activate  # Windows
```

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 4. Configurer les variables d'environnement

Créer un fichier `.env` à la racine avec :

```env
# Base de données (requis)
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/apibank

# Sécurité (requis)
SECRET_KEY=super_secret_key_min_32_chars_1234567890

# Optionnel
ENVIRONMENT=development
APP_NAME=APIBank
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Bootstrap admin (crée un admin au démarrage s'il n'existe pas)
ADMIN_BOOTSTRAP_EMAIL=admin@example.cm
ADMIN_BOOTSTRAP_PASSWORD=AdminPassword123!
ADMIN_BOOTSTRAP_PHONE=+237670000001
ADMIN_BOOTSTRAP_FULL_NAME=Administrateur Principal
```

### 5. Initialiser la base de données

```bash
# Créer les tables
alembic upgrade head

# (Optionnel) Réinitialiser complètement
# alembic downgrade base
# alembic upgrade head
```

### 6. Lancer le serveur

```bash
uvicorn app.main:app --reload --port 8000
```

L'API est disponible sur `http://localhost:8000`

- 📖 **Swagger UI** : http://localhost:8000/docs
- 📚 **ReDoc** : http://localhost:8000/redoc
- ❤️ **Health** : http://localhost:8000/health

### 7. Lancer l'interface graphique React

Le projet inclut désormais un frontend moderne dans le dossier `frontend/`.

```bash
cd frontend
npm install
npm run dev
```

Par défaut, Vite proxy les appels `/api`, `/docs` et `/health` vers `http://localhost:8000`.

Variables utiles :

```env
VITE_BACKEND_URL=http://localhost:8000
VITE_API_BASE_URL=http://localhost:8000
```

L'interface propose :

- connexion JWT et rafraîchissement du token,
- inscription publique avec création de compte courant,
- consultation des comptes,
- virement sécurisé,
- tableau de bord administrateur,
- annuaire utilisateur paginé pour les admins.

---

## 🏗️ Architecture

```
APIBank/
├── main.py                    # Point d'entrée (FastAPI + lifespan)
├── requirements.txt           # Dépendances
├── .env                       # Variables d'environnement (ignoré par git)
├── README.md                  # Ce fichier
├── TESTING.md                 # Guide de test
│
├── app/
│   ├── main.py                # Configuration FastAPI (routers, middlewares, tags)
│   ├── config.py              # BaseSettings (charge depuis .env)
│   ├── database.py            # Moteur SQLAlchemy async + session factory
│   │
│   ├── models/                # Modèles SQLAlchemy
│   │   ├── user.py           # User (email, phone, password_hash, is_admin)
│   │   ├── account.py        # Account (compte courant lié à User)
│   │   └── transaction.py    # Transaction (virement atomique)
│   │
│   ├── schemas/               # Schémas Pydantic (validation + docs OpenAPI)
│   │   ├── user.py           # UserCreate, UserOut, UserList
│   │   ├── account.py        # AccountOut, Balance, etc.
│   │   ├── auth.py           # LoginRequest, TokenResponse
│   │   └── transaction.py    # WireRequest, TransactionOut
│   │
│   ├── routers/               # Endpoints FastAPI
│   │   ├── auth.py           # POST /login, /refresh
│   │   ├── users.py          # POST /users, GET /users (admin)
│   │   ├── accounts.py       # GET /accounts/me
│   │   ├── transactions.py   # POST /transactions/virement
│   │   └── admin.py          # GET /admin/dashboard
│   │
│   ├── controllers/           # Logique métier
│   │   ├── user_controller.py
│   │   ├── account_controller.py
│   │   ├── transaction_controller.py
│   │   └── admin_controller.py
│   │
│   ├── middleware/            # Middlewares personnalisés
│   │   ├── auth.py           # Extraction JWT + injection user
│   │   ├── rate_limit.py     # Configuration SlowAPI
│   │   └── timing.py         # Timing des requêtes (X-Process-Time)
│   │
│   └── utils/
│       ├── security.py       # Hash password, JWT (create, decode)
│       ├── exceptions.py     # Erreurs API structurées
│       ├── pagination.py     # Pagination pour listes
│       └── bootstrap.py      # Seed admin au démarrage
│
├── alembic/                   # Versioning base de données
│   ├── env.py
│   ├── script.py.mako
│   ├── versions/
│   │   └── 001_initial_schema.py
│   └── alembic.ini
│
└── tests/
    ├── manual/
    │   └── test_users_and_transactions.py  # Tests manuels (ASGI)
    └── __init__.py
```

---

## 📡 Endpoints API

Tous les endpoints sont documentés dans Swagger (`/docs`).

### Authentification

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `POST` | `/api/v1/auth/login` | Connexion avec email + mot de passe, retourne JWT |
| `POST` | `/api/v1/auth/refresh` | Rafraîchir le token d'accès via refresh token |

**Exemple login :**
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@example.cm&password=Password123!"
```

### Utilisateurs

| Méthode | Endpoint | Description | Auth |
|---------|----------|-------------|------|
| `POST` | `/api/v1/users` | Créer un nouvel utilisateur (public) | ❌ |
| `GET` | `/api/v1/users` | Lister tous les utilisateurs | ✅ Admin |

**Exemple création :**
```bash
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "marie@example.cm",
    "phone": "+237670123456",
    "full_name": "Marie Kouam",
    "password": "Password123!"
  }'
```

### Comptes

| Méthode | Endpoint | Description | Auth |
|---------|----------|-------------|------|
| `GET` | `/api/v1/accounts/me` | Lister ses comptes | ✅ |

**Réponse :**
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "account_type": "courant",
    "balance_fcfa": 1500.00,
    "currency": "XAF",
    "created_at": "2025-05-04T10:30:00Z"
  }
]
```

### Transactions

| Méthode | Endpoint | Description | Auth |
|---------|----------|-------------|------|
| `POST` | `/api/v1/transactions/virement/from/{account_id}` | Effectuer un virement | ✅ |
| `GET` | `/api/v1/transactions/from/{account_id}` | Lister les virements depuis | ✅ |
| `GET` | `/api/v1/transactions/to/{account_id}` | Lister les virements vers | ✅ |

**Exemple virement :**
```bash
curl -X POST "http://localhost:8000/api/v1/transactions/virement/from/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "to_account_id": "660e8400-e29b-41d4-a716-446655440000",
    "amount_fcfa": 500.00,
    "description": "Remboursement loyer"
  }'
```

### Administration

| Méthode | Endpoint | Description | Auth |
|---------|----------|-------------|------|
| `GET` | `/api/v1/admin/dashboard` | Synthèse : utilisateurs, comptes, transactions | ✅ Admin |

**Réponse :**
```json
{
  "total_users": 42,
  "total_accounts": 42,
  "total_volume_transactions_fcfa": 125000.50,
  "user_growth_7_days": 5,
  "top_transactions": [...]
}
```

### Système

| Méthode | Endpoint | Description | Auth |
|---------|----------|-------------|------|
| `GET` | `/health` | Sonde de santé | ❌ |

---

## 🔐 Authentification JWT

L'API utilise OAuth2 avec JWT (access + refresh tokens).

**Flow :**
1. Client appelle `POST /api/v1/auth/login` avec email + mot de passe
2. API retourne `access_token` (validité courte : 30 min par défaut) + `refresh_token` (7 jours)
3. Client utilise `Authorization: Bearer <access_token>` dans les header
4. Si access_token expire, client appelle `POST /api/v1/auth/refresh` avec refresh_token
5. API retourne un nouveau access_token

**En Swagger :** Cliquez sur le cadenas 🔒 et entrez votre access_token.

---

## 💰 Montants et Devise

- **Devise** : FCFA (Franc CFA, code XAF)
- **Stockage** : En centimes en base (1 FCFA = 100 unités)
- **API** : Les montants sont exposés en FCFA dans les schémas Pydantic
- **Exemple** : 1 500.50 FCFA → stocké comme 150050 en base → retourné 1500.50 dans les réponses

---

## ⚙️ Configuration

Tous les paramètres sont chargés depuis `.env` via Pydantic Settings. Voir `app/config.py`.

| Variable | Défaut | Exemple | Description |
|----------|--------|---------|-------------|
| `DATABASE_URL` | — | `postgresql+asyncpg://user:pw@localhost/apibank` | URL PostgreSQL async |
| `SECRET_KEY` | — | `super_secret_1234567890123456` | Clé de signature JWT (≥32 chars) |
| `ALGORITHM` | `HS256` | — | Algorithme de signature |
| `ENVIRONMENT` | `development` | `production` | Mode (désactive /docs en prod) |
| `APP_NAME` | `APIBank` | — | Titre OpenAPI |
| `ALLOWED_ORIGINS` | `http://localhost:3000,...` | `https://app.example.cm` | Origines CORS |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | — | Durée token d'accès |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | — | Durée token refresh |
| `ADMIN_BOOTSTRAP_*` | `None` | — | Création admin au démarrage |

---

## 🧪 Tests

Voir le fichier `TESTING.md` pour le guide complet de test.

**Lancer les tests manuels :**
```bash
DATABASE_URL='postgresql+asyncpg://...' python tests/manual/test_users_and_transactions.py
```

---

## 📦 Déploiement

### Sur Render

1. Créer un projet Render (PostgreSQL + Web Service)
2. Configurer les variables d'environnement dans le dashboard Render
3. Déployer via GitHub (push sur `main`)
4. L'API redémarre automatiquement

**Fichiers de config :**
- `render.yaml` : Configuration Render (build + démarrage)
- `Dockerfile` : Conteneur LLM (optionnel, Uvicorn suffit)

### Docker Compose (local)

```bash
docker-compose up -d
```

Siehe `docker-compose.yml`.

---

## 🤝 Contribution

Voir `CONTRIBUTING.md`.

---





---

## ❓ Questions ?

- Consultez Swagger sur `http://localhost:8000/docs`
- Lisez `TESTING.md` pour exécuter les tests
- Vérifiez `.env.example` pour la configuration
