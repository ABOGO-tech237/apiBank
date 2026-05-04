# PROMPTS.md - APIBank
# Cursor Chat Prompts (Cmd+K ou Cmd+L) | Aurora IT Corporation
# Copie-colle ces prompts dans Cursor selon le besoin

**AGENT.md** sert aux sessions Agent (Cmd+I) et aux chantiers larges (setup complet par étapes).  
**PROMPTS.md** regroupe des reçus Chat ciblés pour une tâche précise (endpoint, sécurité, migration, etc.).

---

## CREATION D'ENDPOINTS

### Ajouter un utilisateur (POST /users)
```
Dans app/controllers/user_controller.py, implemente create_user(db, data: UserCreate).
- Verifier unicite email avec select(User).where(User.email == data.email)
- Verifier unicite phone
- Hasher password avec security.hash_password
- Status initial : PENDING
- Creer un BankAccount de type COURANT automatiquement avec generate_account_number()
- Retourner UserRead (sans hashed_password)
- HTTPException 400 avec code DUPLICATE_EMAIL ou DUPLICATE_PHONE si conflit
Respecte le style SQLAlchemy 2.0 async. Pas de session.query().
```

### Lister les utilisateurs (GET /users)
```
Dans app/routers/users.py, implemente GET /api/v1/users.
- Query params : skip: int = 0, limit: int = 20, role: UserRole | None, status: UserStatus | None
- Appelle user_controller.get_all_users(db, skip, limit, role, status)
- Retourne UserList : {data, total, skip, limit, has_more}
- Protection : Depends(get_current_admin_user)
- Documenter dans Swagger : summary, description, responses 200/401/403
```

---

## SECURITE

### Verifier JWT sur un endpoint
```
Sur cet endpoint, ajoute la protection JWT.
- Importe get_current_user depuis app.middleware.auth
- Ajoute current_user: Annotated[User, Depends(get_current_user)] comme parametre
- Si admin requis, utilise get_current_admin_user a la place
- Documente la securite dans le decorator FastAPI avec responses={401: ..., 403: ...}
```

### Generer un numero de compte unique
```
Dans app/utils/security.py, cree generate_account_number() -> str.
- Format : CM + 2 chiffres aleatoires + 10 chiffres timestamp+uuid
- Total 14 caracteres
- Verifier unicite en DB avant de retourner
- Signature : async def generate_account_number(db: AsyncSession) -> str
```

---

## BASE DE DONNEES

### Fixer la connexion Neon
```
Dans app/database.py, corrige la connexion Neon :
- DATABASE_URL doit utiliser postgresql+asyncpg://
- Remplacer automatiquement postgresql:// si necessaire
- Ajouter connect_args={"ssl": "require"}
- Ajouter pool_pre_ping=True pour resilience serverless
- Ajouter pool_size=5, max_overflow=10
```

### Ajouter un index de performance
```
Sur le model [NOM_DU_MODEL], ajoute un index composite sur [COLONNES].
Utilise Index("ix_nom", Model.col1, Model.col2) dans __table_args__.
```

---

## TRANSACTIONS

### Virement atomique
```
Dans transaction_controller.py, implemente virement(db, from_id, to_id, amount_fcfa, description).
Le virement DOIT etre atomique : utilise "async with db.begin():" pour tout englober.
Si une exception survient, le rollback est automatique.
Etapes :
1. Charger les deux comptes avec SELECT FOR UPDATE (with_for_update())
2. Verifier soldes et plafonds
3. Calculer frais : 0.5%, min 100 FCFA, max 5000 FCFA
4. Debiter from_account.balance_centimes
5. Crediter to_account.balance_centimes
6. Creer la Transaction avec fee_centimes
7. Tout dans le meme bloc atomique
```

---

## SWAGGER

### Documenter un endpoint existant
```
Ameliore la documentation Swagger de cet endpoint :
- Ajoute summary (titre court)
- Ajoute description (explication detaillee en francais)
- Ajoute responses avec tous les codes HTTP possibles et leur description
- Ajoute des exemples de body avec openapi_examples
- Assure-toi que le schema de retour est correct
```

### Ajouter un exemple de requete Swagger
```
Sur l'endpoint [ENDPOINT], ajoute des exemples de body Swagger.
Utilise openapi_examples dans le Annotated Body :
Body(openapi_examples={
    "client_standard": {
        "summary": "Client particulier",
        "value": { ... }
    },
    "entreprise": {
        "summary": "Compte entreprise",
        "value": { ... }
    }
})
```

---

## GESTION D'ERREURS

### Standardiser les erreurs
```
Remplace toutes les HTTPException de ce fichier par le format standard APIBank :
raise HTTPException(
    status_code=XXX,
    detail={
        "code": "CODE_ERREUR_CAPS",
        "message": "Message lisible en francais",
        "field": "nom_du_champ_concerne_ou_null"
    }
)
Utilise les codes definis dans .cursor/rules (fichier des regles projet APIBank).
```

---

## ADMIN

### Dashboard stats
```
Dans admin_controller.py, implemente get_dashboard_stats(db: AsyncSession) -> dict.
Utilise des requetes SQLAlchemy async pour calculer :
- total_users : COUNT(users)
- active_users : COUNT(users WHERE status='active')
- transactions_today : COUNT(transactions WHERE DATE(created_at) = TODAY)
- volume_today_fcfa : SUM(amount_centimes WHERE DATE = TODAY) / 100
- total_balance_fcfa : SUM(bank_accounts.balance_centimes) / 100
Optimise : une seule requete par metrique, pas de for loop Python.
```

---

## DEPLOIEMENT RENDER

### Verifier la config Render
```
Verifie et complete render.yaml pour APIBank :
- Service type web, env python
- Build : pip install + alembic upgrade head
- Start : uvicorn avec --host 0.0.0.0 --port $PORT
- Health check : /health
- Variables d'env : DATABASE_URL, SECRET_KEY, ENVIRONMENT, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
- Auto-deploy depuis main branch
```

### Preparer pour la production
```
Prepare APIBank pour le deploiement en production :
1. Dans config.py, desactiver docs_url et redoc_url si ENVIRONMENT=production
2. Ajouter rate limiting sur les endpoints publics (slowapi)
3. Ajouter un middleware de logging des requetes avec temps de reponse
4. Verifier que toutes les variables sensibles viennent de os.environ
5. Ajouter ALLOWED_ORIGINS depuis une variable d'env pour CORS
```

---

## MIGRATIONS

### Creer une migration
```
Genere une migration Alembic pour APIBank.
1. Verifie que tous les models sont importes dans alembic/env.py
2. Lance : alembic revision --autogenerate -m "description_de_la_migration"
3. Ouvre le fichier genere et verifie upgrade() et downgrade()
4. Lance : alembic upgrade head
Si erreur asyncpg, verifie que DATABASE_URL utilise postgresql+asyncpg://
```

---

## DEBUGGING

### Debugger une requete SQLAlchemy
```
Cette requete SQLAlchemy ne retourne pas les bons resultats.
Ajoute echo=True temporairement dans create_async_engine pour voir le SQL genere.
Puis explique ce que la requete fait et propose une correction.
Rappel : utiliser select(), where(), scalars(), all() - pas session.query().
```

### Tester un endpoint manuellement
```
Ecris un script Python tests/manual/test_[ENDPOINT].py pour tester cet endpoint.
Utilise httpx.AsyncClient avec base_url="http://localhost:8000".
Teste les cas : succes, erreur validation, non authentifie, non autorise.
Affiche le status code et le body JSON pour chaque cas.
```
