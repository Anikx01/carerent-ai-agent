import logging
from collections.abc import Awaitable, Callable
from typing import Any

from google import genai
from google.genai import types

from app.core.config import get_settings
from app.core.exceptions.errors import LLMUnavailableError
from app.modules.chat.schemas import ChatHistoryMessage

logger = logging.getLogger(__name__)

ToolExecutor = Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]]
MAX_TOOL_ROUNDS = 5
FALLBACK_MODELS: tuple[str, ...] = (
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-4-hydrogen",
    "gemini-helium",
)


def _is_retryable_provider_error(msg: str) -> bool:
    upper = msg.upper()
    return any(
        token in upper
        for token in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "OVERLOADED")
    )


class GeminiChatClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _require_api_key(self) -> str:
        secret = self.settings.GEMINI_API_KEY
        if secret is None or not secret.get_secret_value().strip():
            raise LLMUnavailableError("GEMINI_API_KEY is not configured")
        return secret.get_secret_value().strip()

    async def _run_single_model(
        self,
        aclient: Any,
        *,
        model_name: str,
        system_instruction: str,
        user_message: str,
        tools: types.Tool,
        tool_executor: ToolExecutor,
        history: list[ChatHistoryMessage] | None,
    ) -> tuple[str, str, list[str]]:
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
                parts=[types.Part.from_text(text=user_message.strip())],
            )
        )

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2,
            tools=[tools],
        )

        tools_used: list[str] = []

        for _ in range(MAX_TOOL_ROUNDS):
            response = await aclient.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )

            function_calls = response.function_calls or []
            if not function_calls:
                text = (response.text or "").strip()
                if not text:
                    raise LLMUnavailableError(
                        "Chat provider returned an empty response"
                    )
                return text, model_name, tools_used

            if response.candidates and response.candidates[0].content:
                contents.append(response.candidates[0].content)

            response_parts: list[types.Part] = []
            for call in function_calls:
                tool_name = call.name or ""
                tool_args = dict(call.args or {})
                tools_used.append(tool_name)
                try:
                    result = await tool_executor(tool_name, tool_args)
                except LLMUnavailableError:
                    raise
                except Exception as exc:
                    logger.error(...)
                    result = {"error": str(exc)}

                response_parts.append(
                    types.Part.from_function_response(
                        name=tool_name,
                        response=result,
                    )
                )

            contents.append(types.Content(role="user", parts=response_parts))

        final_response = await aclient.models.generate_content(
            model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.2,
            ),
        )
        text = (final_response.text or "").strip()
        if not text:
            raise LLMUnavailableError("Chat provider returned an empty response")
        return text, model_name, tools_used

    async def run_agent(
        self,
        *,
        system_instruction: str,
        user_message: str,
        tools: types.Tool,
        tool_executor: ToolExecutor,
        history: list[ChatHistoryMessage] | None = None,
    ) -> tuple[str, str, list[str]]:
        api_key = self._require_api_key()
        candidate_models = list(
            dict.fromkeys([self.settings.GEMINI_CHAT_MODEL, *FALLBACK_MODELS])
        )

        last_error: Exception | None = None
        async with genai.Client(api_key=api_key).aio as aclient:
            for model_name in candidate_models:
                try:
                    return await self._run_single_model(
                        aclient,
                        model_name=model_name,
                        system_instruction=system_instruction,
                        user_message=user_message,
                        tools=tools,
                        tool_executor=tool_executor,
                        history=history,
                    )
                except LLMUnavailableError:
                    raise
                except Exception as exc:
                    last_error = exc
                    msg = str(exc)
                    if _is_retryable_provider_error(msg):
                        logger.warning(
                            "Model '%s' busy/rate-limited; falling back: %s",
                            model_name,
                            msg,
                        )
                        continue
                    logger.exception("Gemini agent failed on model '%s'", model_name)
                    raise LLMUnavailableError(f"Chat generation failed: {msg}") from exc

        logger.error("All Gemini fallback models unavailable: %s", last_error)
        raise LLMUnavailableError(
            "Gemini models are temporarily busy. Please try again in a moment."
        ) from last_error
