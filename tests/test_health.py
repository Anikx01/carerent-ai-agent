from httpx import AsyncClient


async def test_health_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["app"] == "CareRent"


async def test_health_db_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/health/db")
    assert resp.status_code == 200
    body = resp.json()
    assert body["database"] == "connected"
    assert body["has_vector"] == "yes"


async def test_root_serves_frontend_ui(client: AsyncClient) -> None:
    resp = await client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "CareRent Dhaka" in resp.text
