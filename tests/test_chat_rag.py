from typing import Any
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient

from app.core.exceptions.errors import LLMUnavailableError
from app.modules.chat.llm import GeminiChatClient
from app.modules.knowledge.models import KnowledgeSource
from app.modules.knowledge.schemas import KnowledgeSearchHit
from app.modules.knowledge.service import KnowledgeService


async def test_agent_executes_live_tools_and_returns_citations(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_hits = [
        KnowledgeSearchHit(
            id=1,
            source=KnowledgeSource.POLICY,
            title="Security Deposit & Refund Policy",
            content="Deposits are refunded within 24 hours via bKash, Nagad, or bank transfer.",
            score=0.92,
        )
    ]
    monkeypatch.setattr(KnowledgeService, "search", AsyncMock(return_value=fake_hits))

    async def fake_run_agent(
        self: GeminiChatClient,
        *,
        tool_executor: Any,
        **kwargs: Any,
    ) -> tuple[str, str, list[str]]:
        quote = await tool_executor(
            "estimate_rental_quote",
            {
                "slug": "foldable-steel-wheelchair",
                "plan": "daily",
                "quantity": 1,
                "duration": 3,
            },
        )
        await tool_executor("search_knowledge_base", {"query": "deposit refund"})
        return (
            f"Total for 3 days is {quote['estimated_total_bdt']} BDT, refunded via bKash.",
            "gemini-3.5-flash-lite",
            ["estimate_rental_quote", "search_knowledge_base"],
        )

    monkeypatch.setattr(GeminiChatClient, "run_agent", fake_run_agent)

    resp = await client.post(
        "/api/v1/chat",
        json={
            "message": "Quote foldable wheelchair for 3 days and explain deposit refunds"
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["grounded"] is True
    assert body["tools_used"] == ["estimate_rental_quote", "search_knowledge_base"]
    assert "3850 BDT" in body["answer"]
    assert len(body["sources"]) == 1
    assert body["sources"][0]["title"] == "Security Deposit & Refund Policy"


async def test_personal_agent_endpoint_requires_auth_and_exposes_bookings_tool(
    client: AsyncClient,
    customer_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    unauth = await client.post("/api/v1/chat/me", json={"message": "Show my bookings"})
    assert unauth.status_code == 401

    async def fake_run_agent(
        self: GeminiChatClient,
        *,
        tool_executor: Any,
        **kwargs: Any,
    ) -> tuple[str, str, list[str]]:
        bookings = await tool_executor("get_my_service_requests", {})
        return (
            f"You currently have {bookings['count']} service request(s) on file.",
            "gemini-3.5-flash-lite",
            ["get_my_service_requests"],
        )

    monkeypatch.setattr(GeminiChatClient, "run_agent", fake_run_agent)

    resp = await client.post(
        "/api/v1/chat/me",
        headers=customer_headers,
        json={"message": "Show my recent bookings"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["grounded"] is True
    assert body["tools_used"] == ["get_my_service_requests"]
    assert "service request(s)" in body["answer"]


async def test_chat_returns_503_when_llm_unavailable(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        GeminiChatClient,
        "run_agent",
        AsyncMock(side_effect=LLMUnavailableError("Rate limit reached")),
    )

    resp = await client.post(
        "/api/v1/chat",
        json={"message": "How do I get my deposit back?"},
    )
    assert resp.status_code == 503
