import logging
import time

import httpx
from sqlalchemy import select

from app.config import settings
from app.db.models import AICall, Embedding, ImageMeta, Job, Post
from app.providers.embeddings import embed
from app.services.classify import ATTEMPTS, BudgetExceeded, calls_today

log = logging.getLogger("embed")


def pending(db) -> list[tuple[str, int, str]]:
    done = set(db.execute(select(Embedding.owner_type, Embedding.owner_id)
                          .where(Embedding.model == settings.embedding_model)).all())
    items = [("image", m.image_id, f"{m.subject}. {m.caption}") for m in db.scalars(select(ImageMeta))]
    items += [("post", p.id, f"{p.title}. {p.body}") for p in db.scalars(select(Post))]
    return [i for i in items if (i[0], i[1]) not in done]


def call_model(db, job, text, model_call, sleep) -> list[float]:
    for attempt in range(1, ATTEMPTS + 1):
        if calls_today(db) >= settings.daily_call_budget:
            raise BudgetExceeded("Daily call budget reached")
        tokens = 0
        try:
            vector = model_call(text)
            tokens = max(1, len(text) // 4)  # estimate: the response has no token count
            return vector
        except httpx.HTTPError as error:
            log.warning("attempt %s failed: %s", attempt, error)
            if attempt == ATTEMPTS:
                raise
        finally:
            db.add(AICall(job_id=job.id, kind="embedding", model=settings.embedding_model,
                          tokens=tokens, cost_usd=tokens * settings.price_embedding_per_m / 1e6))
            db.commit()
            sleep(settings.seconds_between_calls)
        sleep(20 * attempt)


def run_embed_job(db, job: Job, model_call=embed, sleep=time.sleep):
    items = pending(db)
    job.status, job.total, job.done, job.error = "running", len(items), 0, None
    job.attempts += 1
    db.commit()
    failed = 0
    try:
        for owner_type, owner_id, text in items:
            try:
                vector = call_model(db, job, text, model_call, sleep)
            except httpx.HTTPError:
                failed += 1
                continue
            db.add(Embedding(owner_type=owner_type, owner_id=owner_id,
                             model=settings.embedding_model, vector=vector))
            job.done += 1
            db.commit()
        job.status = "failed" if failed else "done"
        job.error = f"{failed} item(s) failed" if failed else None
    except BudgetExceeded as error:
        job.status, job.error = "failed", str(error)
    db.commit()
    if job.status == "failed":
        log.error("ALERT job %s failed: %s", job.id, job.error)
