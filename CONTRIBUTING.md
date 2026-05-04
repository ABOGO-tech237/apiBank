# CONTRIBUTING.md — Guide de Contribution APIBank

Merci de votre intérêt pour APIBank ! Ce guide explique comment contribuer au projet.

---

## 📋 Table des Matières

1. [Code de Conduite](#code-de-conduite)
2. [Avant de Commencer](#avant-de-commencer)
3. [Workflow de Contribution](#workflow-de-contribution)
4. [Convention de Code](#convention-de-code)
5. [Tests](#tests)
6. [Documentation](#documentation)
7. [Pull Requests](#pull-requests)

---

## Code de Conduite

En participant à ce projet, vous acceptez de :
- **Respecter** les contributeurs et mainteneurs
- **Signaler** les bugs et proposer des améliorations constructives
- **Écrire du code** lisible, maintenable et testé
- **Ne pas** abuserdu système pour des fins malveillantes

---

## Avant de Commencer

### Forker et Cloner

```bash
# 1. Forker sur GitHub (UI)
# 2. Cloner votre fork
git clone https://github.com/YOUR_USERNAME/APIBank.git
cd APIBank

# 3. Ajouter le remote upstream pour rester à jour
git remote add upstream https://github.com/ORIGINAL_OWNER/APIBank.git
```

### Configurer l'Environnement

```bash
# Créer virtualenv
python3 -m venv venv
source venv/bin/activate

# Installer en mode développement
pip install -r requirements.txt

# Créer .env
cp .env.example .env
# Éditer .env avec vos paramètres locaux

# Initialiser la base
alembic upgrade head
```

### Vérifier que les Tests Passent

```bash
DATABASE_URL='postgresql+asyncpg://...' \
python tests/manual/test_users_and_transactions.py
```

---

## Workflow de Contribution

### 1️⃣ Créer une Branche

```bash
# Mettre à jour main
git fetch upstream
git checkout main
git merge upstream/main

# Créer une branche descriptive
git checkout -b feature/user-profile-page
# ou
git checkout -b fix/auth-token-expiry
# ou
git checkout -b docs/api-endpoints-guide
```

**Convention de noms :**
- `feature/...` pour une nouvelle fonctionnalité
- `fix/...` pour un bug fix
- `docs/...` pour de la documentation
- `refactor/...` pour du refactoring
- `test/...` pour des tests

### 2️⃣ Faire des Changements

Éditer les fichiers. Quelques règles :

- ✅ **Changements atomiques** : Une branche = un objectif (pas plusieurs bugs + features)
- ✅ **Code lisible** : Noms clairs, fonctions courtes
- ✅ **Pas de console.log ou print()** : Utiliser le logging `logging.getLogger(__name__)`
- ✅ **Tests** : Ajouter des tests unitaires / manuels pour vos changements
- ❌ **Ne pas modifier** la structure base de données sans passer par Alembic
- ❌ **Ne pas commiter** les fichiers `.env`, `__pycache__`, `venv`, etc.

### 3️⃣ Lancer les Tests Localement

```bash
# Tests manuels
DATABASE_URL='postgresql+asyncpg://...' python tests/manual/test_users_and_transactions.py

# Lancer l'API et faire des appels manuels
uvicorn main:app --reload --port 8000

# Dans un autre terminal
curl -X GET http://localhost:8000/health
```

### 4️⃣ Commiter

```bash
# Vérifier les changements
git status
git diff

# Commiter (messages clair et en français)
git add app/routers/new_endpoint.py tests/manual/test_new_endpoint.py
git commit -m "feat: ajouter endpoint POST /api/v1/new-feature

Détails : Explique brièvement ce que ça fait et pourquoi.
- Point 1
- Point 2

Fixes #123"  # Si c'est un issue
```

**Convention de commits :**
- `feat:` nouvelle fonctionnalité
- `fix:` correction de bug
- `docs:` documentation
- `refactor:` restructuration (sans changement fonctionnel)
- `test:` tests unitaires / manuels
- `chore:` dépendances, config, CI/CD

### 5️⃣ Pousser et Créer une PR

```bash
# Pousser vers votre fork
git push origin feature/user-profile-page

# Créer une PR sur GitHub (UI)
```

---

## Convention de Code

### 1. Structure Générale

Respect de la structure du projet :

```
app/
├── routers/       # Endpoints FastAPI
├── controllers/   # Logique métier
├── models/        # SQLAlchemy
├── schemas/       # Pydantic validation
├── middleware/    # Middlewares
├── utils/         # Utilitaires
└── services/      # Services (cache, etc.)
```

### 2. Style Python

- **Black** : Formatage automatique
- **Type hints** : Toujours typer les fonctions

```python
# ✅ BON
from typing import Optional
from sqlalchemy import select
from app.models.user import User

async def get_user(user_id: str) -> Optional[User]:
    """Récupère un utilisateur par ID."""
    stmt = select(User).where(User.id == user_id)
    return await db.scalar(stmt)

# ❌ MAUVAIS
def get_user(user_id):  # Pas de types
    return db.query(User).filter(User.id == user_id).first()  # Non-async
```

### 3. Logging au lieu de print()

```python
# ✅ BON
import logging
logger = logging.getLogger(__name__)

logger.info(f"User {user_id} created successfully")
logger.error(f"Failed to create user: {exc}")

# ❌ MAUVAIS
print(f"User created: {user}")  # Pour le débogage seulement
```

### 4. Gestion des Erreurs

```python
# ✅ BON
from fastapi import HTTPException

@app.post("/...")
async def some_endpoint():
    try:
        # logique
        pass
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

# ❌ MAUVAIS
@app.post("/...")
async def some_endpoint():
    # pas de try/except → 500 error
    pass
```

### 5. Commentaires et Docstrings

```python
# ✅ Bon : docstring descriptive
def transfer_funds(
    from_account_id: str,
    to_account_id: str,
    amount_fcfa: float,
) -> Transaction:
    """Effectue un virement atomique entre deux comptes.

    Acquiert les verrous sur les soldes (SELECT FOR UPDATE) pour éviter
    les conditions de course.

    Args:
        from_account_id: UUID du compte source
        to_account_id: UUID du compte destination
        amount_fcfa: Montant en FCFA

    Returns:
        Objet Transaction créé

    Raises:
        ValueError: Si solde insuffisant ou comptes invalides
    """
    # logique...

# ❌ Mauvais : commentaire inessentiel
def transfer_funds(...):
    # Transférer l'argent
    # ...
```

### 6. Formatage FastAPI

```python
# ✅ BON
from fastapi import APIRouter
from app.schemas.user import UserCreate, UserOut

router = APIRouter(prefix="/api/v1/users", tags=["Utilisateurs"])

@router.post(
    "",
    status_code=201,
    summary="Créer un utilisateur",
    response_model=UserOut,
)
async def create_user(user: UserCreate) -> UserOut:
    """Crée un nouvel utilisateur avec compte courant automatique."""
    # ...

# ❌ Mauvais : pas de description, status code implicite
@app.post("/users")
async def create_user(user: UserCreate):
    # ...
```

---

## Tests

### Tests Manuels Requis

Avant de soumettre une PR, exécuter :

```bash
# 1. Lancer l'API
uvicorn main:app --reload --port 8000

# 2. Dans un autre terminal, lancer le script de test
DATABASE_URL='postgresql+asyncpg://...' python tests/manual/test_users_and_transactions.py

# 3. Consulter Swagger pour les nouveaux endpoints
open http://localhost:8000/docs
```

### Ajouter des Tests Manuels pour Votre Feature

Éditez `tests/manual/test_users_and_transactions.py` et ajoutez un cas :

```python
async def main() -> None:
    # ... code existant ...

    # 🆕 Nouveau test
    print("\n=== Test ma nouvelle feature ===")
    r = await client.post("/api/v1/new-endpoint", json={"param": "value"})
    await print_case("POST /new-endpoint", r)
```

### Checklist Avant PR

- [ ] Tous les tests manuels passent (`TESTING.md`)
- [ ] Swagger `/docs` affiche les nouveaux endpoints correctement
- [ ] Pas de 500 errors ou exceptions non gérées
- [ ] Rate limiting fonctionne (`GET /health` x 200 dans la minute)
- [ ] Base de données : nouvelle migration si changements de schéma

---

## Documentation

### Mettre à Jour README.md

Si vous ajoutez un endpoint :

```markdown
### `POST /api/v1/new-endpoint`

**Description :** Brève explication.

**Requête :**
\`\`\`json
{
  "param1": "value1"
}
\`\`\`

**Réponse (200) :**
\`\`\`json
{
  "id": "...",
  "result": "..."
}
\`\`\`
```

### Mettre à Jour TESTING.md

Ajouter un cas de test pour votre feature :

```markdown
### ✅ Cas : Nouvelle Feature

| Ingrédient | Valeur |
|-----------|--------|
| POST | `/api/v1/new-endpoint` |
| Param | `value` |
| **Résultat** | **200 OK** |

\`\`\`bash
curl ...
\`\`\`
```

---

## Pull Requests

### Avant de Créer la PR

1. **Sync avec main** :
   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

2. **Tests locaux** : Tout passe ✅

3. **Standards de code** : Vérifier la structure, type hints, docstrings

### Template de PR

```markdown
## Description
Brève description de ce que change cette PR.

## Type de changement
- [ ] Bug fix
- [ ] Nouvelle fonctionnalité
- [ ] Documentation
- [ ] Refactoring

## Tests effectués
- [ ] Tests manuels exécutés
- [ ] Aucun 500 error
- [ ] Swagger `/docs` à jour

## Checklist finale
- [ ] Code suit la convention du projet
- [ ] Documentation mise à jour
- [ ] Pas de secrets/credentials commitées
- [ ] Messages de commit clairs

## Issues liées
Fixes #123
```

### Cycle de Review

1. **Soumettre la PR** sur GitHub
2. **Mainteneur review** (demande peut-être des changements)
3. **Répondre aux commentaires** en pushant de nouveaux commits
4. **Merge** une fois validé ✅

---

## ⚠️ Bonnes Pratiques

### ✅ À FAIRE

- ✅ Utiliser des noms explicites (`get_user_by_email` plutôt que `get_u`)
- ✅ Garder les fonctions courtes (< 50 lignes idéalement)
- ✅ Vérifier les montants en centimes (`1500.50 FCFA = 150050` en base)
- ✅ Type hints partout
- ✅ Docstrings sur les fonctions publiques
- ✅ Tests manuels avant PR
- ✅ Messages de commit descriptifs

### ❌ À ÉVITER

- ❌ Commiter `.env`, `__pycache__`, `*.pyc`
- ❌ Modifier le schéma BD sans Alembic migration
- ❌ Utiliser `print()` au lieu de `logging`
- ❌ Hard-coder des valeurs (utiliser `config.py`)
- ❌ Mélanger plusieurs features dans une PR
- ❌ Commit massif sans description
- ❌ Ignorer les tests
- ❌ Lever des exceptions non gérer exposées au client

---

## Questions ?

- Consultez le **README.md**
- Consultez **TESTING.md**
- Ouvrez une **issue** GitHub

Merci de votre contribution ! 🚀

---

**Heureux de coder !**
