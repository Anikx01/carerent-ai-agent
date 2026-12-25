from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def login_and_get_headers(
    client: AsyncClient,
    email: str,
    password: str,
) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def customer_headers(client: AsyncClient) -> dict[str, str]:
    return await login_and_get_headers(
        client, "customer@carerent.com.bd", "Customer@1234"
    )


@pytest.fixture
async def coordinator_headers(client: AsyncClient) -> dict[str, str]:
    return await login_and_get_headers(
        client, "coordinator@carerent.com.bd", "Coord@1234"
    )


@pytest.fixture
async def admin_headers(client: AsyncClient) -> dict[str, str]:
    return await login_and_get_headers(client, "admin@carerent.com.bd", "Admin@1234")
