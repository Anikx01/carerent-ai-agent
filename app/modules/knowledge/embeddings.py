import math

from google import genai
from google.genai import types

from app.core.config import get_settings
from app.core.exceptions.errors import LLMUnavailableError

BATCH_SIZE = 20


def _l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return vector
    return [v / norm for v in vector]


class GeminiEmbeddingClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def _require_api_key(self) -> str:
        secret = self.settings.GEMINI_API_KEY
        if secret is None or not secret.get_secret_value().strip():
            raise LLMUnavailableError("GEMINI_API_KEY is not configured")
        return secret.get_secret_value().strip()

    async def _embed(self, texts: list[str], task_type: str) -> list[list[float]]:
        if not texts:
            return []

        api_key = self._require_api_key()
        config = types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=self.settings.EMBEDDING_DIMENSIONS,
        )

        vectors: list[list[float]] = []
        try:
            async with genai.Client(api_key=api_key).aio as aclient:
                for start in range(0, len(texts), BATCH_SIZE):
                    batch = texts[start : start + BATCH_SIZE]
                    response = await aclient.models.embed_content(
                        model=self.settings.GEMINI_EMBEDDING_MODEL,
                        contents=batch,
                        config=config,
                    )
                    if not response.embeddings:
                        raise LLMUnavailableError(
                            "Embedding provider returned empty result"
                        )
                    for item in response.embeddings:
                        if not item.values:
                            raise LLMUnavailableError("Missing embedding vector values")
                        vectors.append(_l2_normalize(list(item.values)))
        except LLMUnavailableError:
            raise
        except Exception as exc:
            raise LLMUnavailableError(f"Embedding generation failed: {exc}") from exc

        return vectors

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return await self._embed(texts, task_type="RETRIEVAL_DOCUMENT")

    async def embed_query(self, text: str) -> list[float]:
        vectors = await self._embed([text], task_type="RETRIEVAL_QUERY")
        return vectors[0]
