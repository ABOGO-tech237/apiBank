"""Tests manuelles contre l'application (sans serveur) via transport ASGI.

Configurer DATABASE_URL puis lancer depuis la racine APIBank :

  DATABASE_URL='postgresql+asyncpg://…' PYTHONPATH=. python tests/manual/test_users_and_transactions.py

Creer ADMIN_BOOTSTRAP_EMAIL / ADMIN_BOOTSTRAP_PASSWORD dans `.env` pour les scenarios admin.

"""

from __future__ import annotations

import asyncio
import os
import secrets
from typing import Any, Dict, List
from urllib.parse import urlencode
from uuid import uuid4

from httpx import ASGITransport, AsyncClient


def random_cm_phone() -> str:
    suffix = "".join(str(secrets.randbelow(10)) for _ in range(9))
    return f"+237{suffix}"


async def print_case(title: str, response) -> None:
    print("\n===", title, "===")
    print("status:", response.status_code)
    print("body:", response.text)


async def login(client: AsyncClient, email: str, password: str) -> Dict[str, Any]:
    payload = {"username": email, "password": password}
    r = await client.post(
        "/api/v1/auth/login",
        data=urlencode(payload),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        return r.json()
    except Exception:
        return {}


async def main() -> None:
    if not os.environ.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL est requis pour ce script.")

    from app.main import app  # import retarde pour charger les settings

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        token = uuid4().hex[:8]
        payload_a = {
            "email": f"client_a_{token}@example.cm",
            "phone": random_cm_phone(),
            "full_name": "Marie Kouam",
            "password": "Password123!",
        }
        r = await client.post("/api/v1/users", json=payload_a)
        await print_case("POST /users succès", r)

        r_bad_phone = await client.post(
            "/api/v1/users",
            json={**payload_a, "phone": "+33000000"},
        )
        await print_case("POST /users validation téléphone", r_bad_phone)

        r_unauth_list = await client.get("/api/v1/users")
        await print_case("GET /users sans JWT", r_unauth_list)

        tokens_a = await login(client, payload_a["email"], payload_a["password"])
        access_a = tokens_a.get("access_token")
        headers_a = {"Authorization": f"Bearer {access_a}"}

        if access_a:
            r_forbidden_list = await client.get("/api/v1/users", headers=headers_a)
            await print_case("GET /users client JWT (403 attendue)", r_forbidden_list)

            r_accounts = await client.get("/api/v1/accounts/me", headers=headers_a)
            await print_case("GET /accounts/me client A", r_accounts)

        bootstrap_email = os.environ.get("ADMIN_BOOTSTRAP_EMAIL")
        bootstrap_pw = os.environ.get("ADMIN_BOOTSTRAP_PASSWORD")
        if bootstrap_email and bootstrap_pw:
            admin_tokens = await login(client, bootstrap_email, bootstrap_pw)
            admin_access = admin_tokens.get("access_token")
            headers_admin = {"Authorization": f"Bearer {admin_access}"}
            if admin_access:
                r_admin_list = await client.get("/api/v1/users", headers=headers_admin)
                await print_case("GET /users admin JWT", r_admin_list)
                r_dash = await client.get("/api/v1/admin/dashboard", headers=headers_admin)
                await print_case("GET /admin/dashboard", r_dash)
        else:
            print("\n>>> Cas admin ignorés — définissez ADMIN_BOOTSTRAP_EMAIL / MOT_DE_PASSE")

        payload_b = {
            "email": f"client_b_{token}@example.cm",
            "phone": random_cm_phone(),
            "full_name": "Paul Mekinda",
            "password": "Password234!",
        }
        r_user_b = await client.post("/api/v1/users", json=payload_b)
        await print_case("POST /users client B", r_user_b)
        tokens_b = await login(client, payload_b["email"], payload_b["password"])

        acc_a_ids: List[Dict[str, Any]] = []
        acc_b_ids: List[Dict[str, Any]] = []
        if tokens_a.get("access_token"):
            resp_acc_a = await client.get(
                "/api/v1/accounts/me",
                headers={"Authorization": f"Bearer {tokens_a['access_token']}"},
            )
            data_a = resp_acc_a.json()
            if isinstance(data_a, list):
                acc_a_ids = data_a
        if tokens_b.get("access_token"):
            resp_acc_b = await client.get(
                "/api/v1/accounts/me",
                headers={"Authorization": f"Bearer {tokens_b['access_token']}"},
            )
            data_b = resp_acc_b.json()
            if isinstance(data_b, list):
                acc_b_ids = data_b

        if access_a and acc_a_ids and acc_b_ids:
            from_uuid = acc_a_ids[0]["id"]
            to_uuid = acc_b_ids[0]["id"]
            r_wire = await client.post(
                f"/api/v1/transactions/virement/from/{from_uuid}",
                json={"to_account_id": to_uuid, "amount_fcfa": 250.00, "description": "Test manuel"},
                headers={"Authorization": f"Bearer {access_a}"},
            )
            await print_case("POST /transactions/virement sans solde (INSUFFICIENT_FUNDS)", r_wire)

        if tokens_a.get("refresh_token"):
            r_refresh = await client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": tokens_a["refresh_token"]},
            )
            await print_case("POST /auth/refresh", r_refresh)


if __name__ == "__main__":
    asyncio.run(main())
