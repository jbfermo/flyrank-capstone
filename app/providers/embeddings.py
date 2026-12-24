import httpx

from app.config import settings


def embed(text: str) -> list[float]:
    model = f"models/{settings.embedding_model}"
    response = httpx.post(
        f"https://generativelanguage.googleapis.com/v1beta/{model}:embedContent",
        headers={"x-goog-api-key": settings.gemini_api_key},
        json={"model": model, "content": {"parts": [{"text": text}]},
              "taskType": "SEMANTIC_SIMILARITY"},
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["embedding"]["values"]
