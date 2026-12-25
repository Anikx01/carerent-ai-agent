from httpx import AsyncClient


async def test_me_requires_token_and_returns_profile(
    client: AsyncClient,
    customer_headers: dict[str, str],
) -> None:
    unauth = await client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    authed = await client.get("/api/v1/auth/me", headers=customer_headers)
    assert authed.status_code == 200
    assert authed.json()["email"] == "customer@carerent.com.bd"
    assert authed.json()["role"] == "customer"


async def test_users_list_is_admin_only(
    client: AsyncClient,
    customer_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    forbidden = await client.get("/api/v1/users", headers=customer_headers)
    assert forbidden.status_code == 403

    allowed = await client.get("/api/v1/users", headers=admin_headers)
    assert allowed.status_code == 200
    emails = {u["email"] for u in allowed.json()}
    assert "admin@carerent.com.bd" in emails


async def test_public_equipment_and_diagnostics_filters(client: AsyncClient) -> None:
    eq_resp = await client.get("/api/v1/equipment", params={"category": "oxygen"})
    assert eq_resp.status_code == 200
    slugs = [item["slug"] for item in eq_resp.json()]
    assert "oxygen-concentrator-5l" in slugs

    diag_resp = await client.get("/api/v1/diagnostics", params={"search": "creatinine"})
    assert diag_resp.status_code == 200
    codes = [item["code"] for item in diag_resp.json()]
    assert "REN-01" in codes


async def test_customer_cannot_create_equipment(
    client: AsyncClient,
    customer_headers: dict[str, str],
) -> None:
    resp = await client.post(
        "/api/v1/equipment",
        headers=customer_headers,
        json={
            "name": "Unauthorized Item",
            "slug": "unauthorized-item",
            "category": "mobility",
            "daily_rate_bdt": 100,
            "monthly_rate_bdt": 1500,
            "deposit_bdt": 1000,
            "stock": 1,
            "description": "Should be rejected by RBAC.",
        },
    )
    assert resp.status_code == 403
