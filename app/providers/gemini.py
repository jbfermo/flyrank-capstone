import base64
from pathlib import Path

import httpx

from app.config import settings

PROMPT = (
    "Describe the main animal or object in this image. "
    "subject: its common name in lowercase, such as 'red fox' or 'wolf'; "
    "for any domestic dog breed use 'dog' and for any bear species use 'bear', "
    "for any deer species use 'deer'. Put the breed or species in attributes. "
    "category: one broad word such as 'animal'. caption: one factual sentence. "
    "confidence: from 0 to 1, how sure you are of the subject. "
    "Use a low value if it is blurry, distant, hidden or could be a lookalike."
)

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "subject": {"type": "STRING"},
        "category": {"type": "STRING"},
        "attributes": {"type": "ARRAY", "items": {"type": "STRING"}},
        "caption": {"type": "STRING"},
        "confidence": {"type": "NUMBER"},
    },
    "required": ["subject", "category", "attributes", "caption", "confidence"],
}

MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


def classify(path: Path) -> tuple[str, int, int]:
    """Return (raw JSON text, input tokens, output tokens). Only pixels are sent, never the name."""
    image = base64.b64encode(path.read_bytes()).decode()
    response = httpx.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{settings.vision_model}:generateContent",
        headers={"x-goog-api-key": settings.gemini_api_key},
        json={
            "contents": [{"parts": [
                {"inline_data": {"mime_type": MIME[path.suffix.lower()], "data": image}},
                {"text": PROMPT},
            ]}],
            "generationConfig": {"responseMimeType": "application/json", "responseSchema": SCHEMA},
        },
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    usage = data.get("usageMetadata", {})
    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    output = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
    return text, usage.get("promptTokenCount", 0), output
