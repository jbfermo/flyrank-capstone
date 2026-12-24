import math

from sqlalchemy import select

from app.config import settings
from app.db.models import Embedding, Image, ImageMeta, Post, Suggestion
from app.guard.rules import evaluate


class NotReady(Exception):
    pass


def cosine(a: list[float], b: list[float]) -> float:
    norm = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b, strict=True)) / norm if norm else 0.0


def vectors(db, owner_type: str) -> dict[int, list[float]]:
    rows = db.scalars(select(Embedding).where(Embedding.owner_type == owner_type,
                                              Embedding.model == settings.embedding_model))
    return {r.owner_id: r.vector for r in rows}


def judge(db, post: Post) -> list[dict]:
    """Every embedded image, best similarity first, each with the guard's verdict."""
    post_vector = vectors(db, "post").get(post.id)
    images = vectors(db, "image")
    if post_vector is None or not images:
        raise NotReady("Embeddings are missing: run POST /embeddings/batch first")
    rows = db.execute(select(Image, ImageMeta).join(ImageMeta, ImageMeta.image_id == Image.id))
    results = []
    for image, meta in rows:
        if image.id not in images:
            continue
        score = cosine(post_vector, images[image.id])
        verdict = evaluate(post.subject, meta.subject, score, meta.confidence,
                           threshold=settings.similarity_threshold,
                           min_confidence=settings.min_confidence)
        results.append({"image_id": image.id, "path": image.path, "subject": meta.subject,
                        "score": round(score, 4), "accepted": verdict.accepted,
                        "reasons": verdict.reasons})
    return sorted(results, key=lambda r: r["score"], reverse=True)


def record(db, post_id: int, result: dict) -> dict:
    row = db.scalar(select(Suggestion).where(Suggestion.post_id == post_id,
                                             Suggestion.image_id == result["image_id"]))
    if not row:
        row = Suggestion(post_id=post_id, image_id=result["image_id"])
        db.add(row)
    row.score, row.accepted, row.reasons = result["score"], result["accepted"], result["reasons"]
    db.flush()
    return {"suggestion_id": row.id, **result}


def suggest(db, post: Post, limit: int = 3) -> dict:
    results = judge(db, post)
    accepted = [r for r in results if r["accepted"]][:limit]
    rejected = [r for r in results if not r["accepted"]][:5]
    response = {
        "post_id": post.id,
        "result": "match" if accepted else "no confident match",
        "suggestions": [record(db, post.id, r) for r in accepted],
        "rejected": [record(db, post.id, r) for r in rejected],
    }
    db.commit()
    return response
