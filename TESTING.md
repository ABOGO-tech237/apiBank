# TESTING.md — Guide de Test APIBank

Guide complet pour tester l'API APIBank en local et en production.

---

## 📋 Table des Matières

1. [Prérequis](#prérequis)
2. [Tests Manuels via Scripts](#tests-manuels-via-scripts)
3. [Tests via Swagger UI](#tests-via-swagger-ui)
4. [Tests via cURL](#tests-via-curl)
5. [Cas de Test Clés](#cas-de-test-clés)
6. [Débogage et Troubleshooting](#débogage-et-troubleshooting)

---

## Prérequis

- ✅ API lancée sur `http://localhost:8000`
- ✅ PostgreSQL accessible et `alembic upgrade head` exécuté
- ✅ `.env` configuré avec `DATABASE_URL` et `SECRET_KEY`
- ✅ Variables `ADMIN_BOOTSTRAP_EMAIL` et `ADMIN_BOOTSTRAP_PASSWORD` définies (pour les tests admin)

---

## Tests Manuels via Scripts

### Option 1 : Script Python Automatisé

Le script `tests/manual/test_users_and_transactions.py` teste automatiquement :
- ✅ Création d'utilisateur
- ✅ Validation du téléphone
- ✅ Login (JWT)
- ✅ Accès aux comptes
- ✅ Virements entre comptes
- ✅ Token refresh
- ✅ Endpoints admin

**Lancer :**
```bash
# Depuis la racine APIBank
DATABASE_URL='postgresql+asyncpg://user:password@localhost:5432/apibank' \
ADMIN_BOOTSTRAP_EMAIL='admin@example.cm' \
ADMIN_BOOTSTRAP_PASSWORD='AdminPassword123!' \
PYTHONPATH=. \
python tests/manual/test_users_and_transactions.py
```

**Si vous utilisez un `.env` :**
```bash
python tests/manual/test_users_and_transactions.py
```

**Output attendu :**
```
=== POST /users succès ===
status: 201
body: {"id": "...", "email": "...", "phone": "...", "is_admin": false, "created_at": "..."}

=== POST /users validation téléphone ===
status: 422
body: {"detail": "..."}

=== GET /users sans JWT ===
status: 403
body: ...

...

=== POST /transactions/virement sans solde ===
status: 400
body: {"detail": "INSUFFICIENT_FUNDS"}
```

---

## Tests via Swagger UI

### 1. Ouvrir Swagger

Naviguer vers : **http://localhost:8000/docs**

### 2. Créer un utilisateur

```
POST /api/v1/users
Parameters: (aucun)
Body:
{
  "email": "test@example.cm",
  "phone": "+237670123456",
  "full_name": "Test User",
  "password": "Password123!"
}
```

**Réponse attendue (201) :**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "test@example.cm",
  "phone": "+237670123456",
  "full_name": "Test User",
  "is_admin": false,
  "created_at": "2025-05-04T10:30:00Z"
}
```

### 3. Se connecter (login)

```
POST /api/v1/auth/login
Parameters: (aucun)
Body (form-data):
username: test@example.cm
password: Password123!
```

**Réponse attendue (200) :**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 4. Autoriser avec le Token

- Cliquez sur le cadenas 🔒 en haut à droite
- Collez le `access_token` dans le champ "Authorization"
- Cliquez "Authorize"
- Cliquez "Close"

Tous les endpoints maintenant utilisent votre token JWT.

### 5. Consulter ses comptes

```
GET /api/v1/accounts/me
```

**Réponse attendue (200) :**
```json
[
  {
    "id": "660e8400-e29b-41d4-a716-446655440000",
    "account_type": "courant",
    "balance_fcfa": 0.00,
    "currency": "XAF",
    "created_at": "2025-05-04T10:30:00Z"
  }
]
```

### 6. Effectuer un virement (entre deux utilisateurs)

**Prérequis :** Avoir deux utilisateurs avec au moins un compte chacun.

**Étapes :**
1. Créer 2 utilisateurs (User A et User B)
2. Login avec User A, noter ses `account_id` via `GET /accounts/me`
3. Login avec User B, noter son `account_id`
4. Logger avec User A à nouveau
5. POST vers `/api/v1/transactions/virement/from/{account_id_A}` :

```
POST /api/v1/transactions/virement/from/550e8400-e29b-41d4-a716-446655440000
Body:
{
  "to_account_id": "660e8400-e29b-41d4-a716-446655440000",
  "amount_fcfa": 100.00,
  "description": "Paiement test"
}
```

**Réponse attendue (sans solde) (400) :**
```json
{
  "detail": "INSUFFICIENT_FUNDS"
}
```

---

## Tests via cURL

### 1. Créer un utilisateur

```bash
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "alice@example.cm",
    "phone": "+237670999999",
    "full_name": "Alice",
    "password": "Password123!"
  }'
```

### 2. Login

```bash
TOKEN=$(curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=alice@example.cm&password=Password123!" \
  -s | jq -r '.access_token')

echo $TOKEN
```

### 3. Récupérer les comptes

```bash
curl -X GET "http://localhost:8000/api/v1/accounts/me" \
  -H "Authorization: Bearer $TOKEN"
```

### 4. Lister tous les utilisateurs (admin only)

```bash
# Login en admin d'abord
ADMIN_TOKEN=$(curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.cm&password=AdminPassword123!" \
  -s | jq -r '.access_token')

# Lister users
curl -X GET "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

### 5. Dashboard admin

```bash
curl -X GET "http://localhost:8000/api/v1/admin/dashboard" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

### 6. Virement

```bash
# Supposant FROM_ACCOUNT_ID et TO_ACCOUNT_ID remplis
curl -X POST "http://localhost:8000/api/v1/transactions/virement/from/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "to_account_id": "660e8400-e29b-41d4-a716-446655440000",
    "amount_fcfa": 50.00,
    "description": "Test virement"
  }'
```

---

## Cas de Test Clés

### ✅ Cas : Inscription valide

| Ingrédient | Valeur |
|-----------|--------|
| POST | `/api/v1/users` |
| Email | `user@example.cm` |
| Téléphone | `+237670123456` (Cameroun ✓) |
| Nom | `Jean Dupont` |
| Mot de passe | `Password123!` |
| **Résultat** | **201 Created + JWT après login** |

```bash
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "jean@example.cm",
    "phone": "+237670123456",
    "full_name": "Jean Dupont",
    "password": "Password123!"
  }'
# → 201 + user object
```

---

### ❌ Cas : Validation téléphone échouée

| Ingrédient | Valeur |
|-----------|--------|
| POST | `/api/v1/users` |
| Téléphone | `+33123456789` (France, doit échouer) |
| **Résultat** | **422 Unprocessable Entity** |

```bash
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "french@example.cm",
    "phone": "+33123456789",
    "full_name": "French User",
    "password": "Password123!"
  }'
# → 422 {"detail": "Phone number must start with +237 (Cameroon)"}
```

---

### ❌ Cas : Email déjà existant

| Ingrédient | Valeur |
|-----------|--------|
| POST | `/api/v1/users` |
| Email | `duplicate@example.cm` (créer 2x) |
| **Résultat** | **409 Conflict (2e appel)** |

```bash
# 1ère création
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Content-Type: application/json" \
  -d '{"email": "dup@example.cm", "phone": "+237670111111", "full_name": "First", "password": "Pass123!"}'
# → 201

# 2e création (même email)
curl -X POST "http://localhost:8000/api/v1/users" \
  -H "Content-Type: application/json" \
  -d '{"email": "dup@example.cm", "phone": "+237670222222", "full_name": "Second", "password": "Pass456!"}'
# → 409 {"detail": "Email already exists"}
```

---

### 🔒 Cas : Accès sans JWT

| Ingrédient | Valeur |
|-----------|--------|
| GET | `/api/v1/users` (liste admin) |
| Authentification | ❌ Aucune |
| **Résultat** | **403 Forbidden** |

```bash
curl -X GET "http://localhost:8000/api/v1/users"
# → 403 {"detail": "Not authenticated"}
```

---

### 💰 Cas : Virement sans solde

| Ingrédient | Valeur |
|-----------|--------|
| POST | `/api/v1/transactions/virement/from/{account_id}` |
| Montant | 500 FCFA |
| Solde | 0 FCFA |
| **Résultat** | **400 Bad Request (INSUFFICIENT_FUNDS)** |

```bash
# User A, compte A (solde = 0)
curl -X POST "http://localhost:8000/api/v1/transactions/virement/from/550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer $TOKEN_A" \
  -H "Content-Type: application/json" \
  -d '{
    "to_account_id": "660e8400-e29b-41d4-a716-446655440000",
    "amount_fcfa": 500.00,
    "description": "Paiement"
  }'
# → 400 {"detail": "INSUFFICIENT_FUNDS"}
```

---

### ✅ Cas : Token refresh

| Ingrédient | Valeur |
|-----------|--------|
| POST | `/api/v1/auth/refresh` |
| Refresh Token | (depuis login) |
| **Résultat** | **200 + nouveau access_token** |

```bash
# 1. Login pour obtenir refresh_token
REFRESH=$(curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=test@example.cm&password=Password123!" \
  -s | jq -r '.refresh_token')

# 2. Refresh
curl -X POST "http://localhost:8000/api/v1/auth/refresh" \
  -H "Content-Type: application/json" \
  -d "{\"refresh_token\": \"$REFRESH\"}"
# → 200 {"access_token": "..."}
```

---

### 👨‍💼 Cas : Dashboard admin

| Ingrédient | Valeur |
|-----------|--------|
| GET | `/api/v1/admin/dashboard` |
| Authentification | ✅ Admin JWT |
| **Résultat** | **200 + synthèse** |

```bash
# Admin login
ADMIN_TOKEN=$(curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.cm&password=AdminPassword123!" \
  -s | jq -r '.access_token')

# Dashboard
curl -X GET "http://localhost:8000/api/v1/admin/dashboard" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
# → 200 {"total_users": 5, "total_accounts": 5, ...}
```

---

### ⏱️ Cas : Rate limiting

L'API est limitée à **100 requêtes par minute** par défaut (voir slowapi).

| Ingrédient | Valeur |
|-----------|--------|
| Requêtes | > 100 / min |
| **Résultat** | **429 Too Many Requests** |

```bash
# Tester la limite (boucle simple)
for i in {1..150}; do
  curl -s -w "Request $i: %{http_code}\n" http://localhost:8000/health
done

# Vous verrez des 200 jusqu'à ~100, puis 429
```

---

## Débogage et Troubleshooting

### Erreur : `DATABASE_URL not found`

**Cause :** `.env` manquant ou `DATABASE_URL` non défini.

**Solution :**
```bash
# Vérifier que .env existe
ls -la .env

# Sinon, le créer
cat > .env << EOF
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/apibank
SECRET_KEY=mysecretkey123456789012345678901
EOF
```

---

### Erreur : `Unauthorized` sur admin endpoints

**Cause :** Token invalide, expiré, ou utilisateur non admin.

**Solution :**
1. Vérifier que `ADMIN_BOOTSTRAP_EMAIL` / `ADMIN_BOOTSTRAP_PASSWORD` sont définis
2. Relancer l'API (le bootstrap crée l'admin au démarrage)
3. Se logger avec les credentials admin
4. Vérifier que le token commence par `"eyJ"`

```bash
# Déboguer le token
curl "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer $TOKEN" \
  -v  # verbose: affiche headers
```

---

### Erreur : `Connection refused` sur PostgreSQL

**Cause :** PostgreSQL non disponible.

**Solution :**
```bash
# Vérifier que Postgres écoute
psql -U postgres -c "SELECT 1;"

# Ou, avec Docker
docker ps | grep postgres

# Ou, lancer Postgres
docker run --rm -e POSTGRES_PASSWORD=password \
  -p 5432:5432 \
  -v pgdata:/var/lib/postgresql/data \
  postgres:15
```

---

### Erreur : `JWT exception` sur protected routes

**Cause :** Token non fourni, expiré, ou signature invalidée.

**Solution :**
```bash
# Vérifier que le token est dans le header
curl -i "http://localhost:8000/api/v1/accounts/me" \
  -H "Authorization: Bearer eyJ..."

# Si 401 : le token est peut-être expiré. Refresher :
curl -X POST "http://localhost:8000/api/v1/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "..."}'
```

---

### Vérifier les logs

**Sur le terminal Uvicorn :**
```bash
uvicorn main:app --reload --log-level debug
```

**Chercher :**
- `ERROR` : erreurs application
- `WARNING` : avertissements
- `INFO` : entrée/sortie requêtes
- `DEBUG` : détails requêtes (avec `--log-level debug`)

---

### Accès réel Swagger en prod ?

Si vous déployez sur Render avec `ENVIRONMENT=production`, Swagger `/docs` est désactivé.

**Pour déboguer en prod :**
- Utiliser `curl` / Postman
- Ou activer temporarily : `ENVIRONMENT=development` (attention : révèle la structure API !)

---

## ✅ Checklist de Test Complet

Avant de valider l'API :

- [ ] Health check (`GET /health`) → 200
- [ ] Création utilisateur valide → 201
- [ ] Validation téléphone Cameroun → 422 avec erreur
- [ ] Création avec email existant → 409
- [ ] Login valide → 200 + access + refresh tokens
- [ ] Login invalide → 401
- [ ] GET `/accounts/me` avec token → 200 + liste comptes
- [ ] GET `/users` sans token → 403
- [ ] GET `/users` avec token client → 403
- [ ] GET `/users` avec token admin → 200
- [ ] Virement sans solde → 400
- [ ] Virement valide (si solde) → 200 + transaction
- [ ] Token refresh → 200 + nouveau access
- [ ] Admin dashboard → 200 + synthèse
- [ ] Rate limiting (>100 req/min) → 429

---

## 📚 Ressources

- **Swagger UI** : http://localhost:8000/docs
- **ReDoc** : http://localhost:8000/redoc
- **README** : `README.md`
- **Code source** : `app/` (routers, controllers, schemas)
- **Tests** : `tests/manual/test_users_and_transactions.py`

---

**Bonne chance avec les tests ! 🚀**
