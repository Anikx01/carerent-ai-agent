from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.chat.llm import GeminiChatClient
from app.modules.chat.schemas import ChatRequest, ChatResponse, ChatSourceCitation
from app.modules.chat.tools import CareRentAgentToolkit
from app.modules.users.models import User

AGENT_SYSTEM_INSTRUCTION = """You are the CareRent AI Care Agent for CareRent in Dhaka, Bangladesh.
CareRent provides home medical equipment rentals and home diagnostic sample collection.

How to use your tools:
1. Always call your tools before answering questions about CareRent prices (in BDT), live stock, rental quotes, diagnostic fasting/turnaround, policies, or user bookings. Never guess numbers from memory.
2. Use `check_equipment_catalog` or `estimate_rental_quote` for live equipment stock and BDT pricing.
3. Use `check_diagnostic_catalog` for live diagnostic test pricing, fasting hours, and home collection info (note: a single flat 150 BDT home collection fee applies per visit).
4. Use `search_knowledge_base` for Dhaka delivery zones, deposit refund rules (bKash/Nagad/bank), prescription requirements, cylinder swaps, and cancellation rules.
5. Use `get_my_service_requests` when an authenticated user asks about their own orders or booking status.
6. Include exact item names, slugs, or test codes from tool results when recommending items.
7. Clinical safety: never diagnose medical conditions, interpret lab results, or recommend oxygen flow rates or medications. For dosing or symptoms, instruct the user to follow their doctor's prescription, and for emergencies advise calling 999 or going to the nearest hospital immediately.
8. Keep replies clear, accurate, and concise for patients and caregivers in Dhaka."""


class ChatService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.llm = GeminiChatClient()

    async def ask(
        self,
        data: ChatRequest,
        *,
        current_user: User | None = None,
    ) -> ChatResponse:
        toolkit = CareRentAgentToolkit(
            self.session,
            current_user=current_user,
            default_top_k=data.top_k,
            source_filter=data.source,
        )

        answer, model_used, tools_used = await self.llm.run_agent(
            system_instruction=AGENT_SYSTEM_INSTRUCTION,
            user_message=data.message,
            tools=toolkit.get_tool_declarations(),
            tool_executor=toolkit.execute,
            history=data.history,
        )

        citations = [
            ChatSourceCitation(
                id=hit.id,
                source=hit.source,
                title=hit.title,
                score=hit.score,
            )
            for hit in sorted(
                toolkit.collected_hits.values(),
                key=lambda h: h.score,
                reverse=True,
            )
        ]

        return ChatResponse(
            answer=answer,
            model=model_used,
            grounded=len(tools_used) > 0,
            tools_used=tools_used,
            sources=citations,
        )
