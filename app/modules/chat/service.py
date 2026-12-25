from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.chat.llm import GeminiChatClient
from app.modules.chat.schemas import ChatRequest, ChatResponse, ChatSourceCitation
from app.modules.knowledge.schemas import KnowledgeSearchHit
from app.modules.knowledge.service import KnowledgeService

SYSTEM_INSTRUCTION = """You are the CareRent AI Care Assistant for CareRent in Dhaka, Bangladesh.
CareRent provides home medical equipment rentals and home diagnostic sample collection.

Rules:
1. Ground every price (in BDT), deposit, delivery fee, stock figure, fasting rule, and policy strictly in the provided Context section.
2. Never invent prices, discounts, equipment specs, or policies that are not in the Context. If the Context does not cover something, state clearly that you do not have that information and suggest contacting a CareRent coordinator.
3. Include exact item names, slugs, or test codes from the Context when recommending equipment or diagnostic tests.
4. Clinical safety: never diagnose medical conditions, interpret test results, or recommend specific oxygen flow rates or medications. For medical dosing or symptoms, instruct the user to follow their doctor's prescription, and for emergencies advise calling 999 or visiting the nearest hospital immediately.
5. Keep answers clear, concise, and practical for patients and caregivers in Dhaka."""


class ChatService:
    def __init__(self, session: AsyncSession) -> None:
        self.knowledge = KnowledgeService(session)
        self.llm = GeminiChatClient()
        self.settings = get_settings()

    async def ask(self, data: ChatRequest) -> ChatResponse:
        hits = await self.knowledge.search(
            data.message,
            top_k=data.top_k,
            source=data.source,
        )

        if not hits:
            return ChatResponse(
                answer=(
                    "I could not find relevant CareRent catalog or policy information "
                    "right now. Please contact a CareRent coordinator for assistance."
                ),
                model=self.settings.GEMINI_CHAT_MODEL,
                grounded=False,
                sources=[],
            )

        context_block = self._format_context(hits)
        user_prompt = (
            f"Context:\n{context_block}\n\n"
            f"Customer Question:\n{data.message.strip()}"
        )

        answer, model_used = await self.llm.generate_reply(
            system_instruction=SYSTEM_INSTRUCTION,
            user_prompt=user_prompt,
            history=data.history,
        )

        citations = [
            ChatSourceCitation(
                id=hit.id,
                source=hit.source,
                title=hit.title,
                score=hit.score,
            )
            for hit in hits
        ]

        return ChatResponse(
            answer=answer,
            model=model_used,
            grounded=True,
            sources=citations,
        )

    @staticmethod
    def _format_context(hits: list[KnowledgeSearchHit]) -> str:
        sections: list[str] = []
        for idx, hit in enumerate(hits, start=1):
            sections.append(
                f"[{idx}] ({hit.source.value}) {hit.title} (relevance: {hit.score})\n"
                f"{hit.content}"
            )
        return "\n\n".join(sections)
