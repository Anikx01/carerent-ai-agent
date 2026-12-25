from google import genai
from google.genai import types

from app.core.config import get_settings
from app.core.exceptions.errors import LLMUnavailableError
from app.modules.chat.schemas import ChatHistoryMessage


class GeminiChatClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _require_api_key(self) -> str:
        secret = self.settings.GEMINI_API_KEY
        if secret is None or not secret.get_secret_value().strip():
            raise LLMUnavailableError("GEMINI_API_KEY is not configured")
        return secret.get_secret_value().strip()

    async def generate_reply(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        history: list[ChatHistoryMessage] | None = None,
    ) -> tuple[str, str]:
        api_key = self._require_api_key()
        model_name = self.settings.GEMINI_CHAT_MODEL

        contents: list[types.Content] = []
        for turn in (history or [])[-6:]:
            gemini_role = "model" if turn.role == "assistant" else "user"
            contents.append(
                types.Content(
                    role=gemini_role,
                    parts=[types.Part.from_text(text=turn.content.strip())],
                )
            )
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_prompt)],
            )
        )

         config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2,
        )
        try:
            async with genai.Client(api_key=api_key).aio as aclient:
                response = await aclient.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=config,
                )
        except LLMUnavailableError:
            raise
        except Exception as exc:
            raise LLMUnavailableError(f"Chat generation failed: {exc}") from exc

        text = (response.text or "").strip()
        if not text:
            raise LLMUnavailableError("Chat provider returned an empty response")

        return text, model_name
