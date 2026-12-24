import hashlib
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
from pydantic import ValidationError
from sqlalchemy import func, select

from app.config import settings
from app.db.models import AICall, Image, ImageMeta, ImageTag, Job, Tag
from app.providers import gemini
from app.schemas.image import ImageMetadata

log = logging.getLogger("classify")
ATTEMPTS = 3


class BudgetExceeded(Exception):
    pass


def calls_today(db) -> int:
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
    return db.scalar(select(func.count()).select_from(AICall).where(AICall.created_at >= start))


def register_images(db) -> list[Image]:
    root = Path(settings.image_dir)
    images = []
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() not in gemini.MIME:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        image = db.scalar(select(Image).where(Image.sha256 == digest))
        if not image:
            image = Image(path=path.relative_to(root).as_posix(), sha256=digest)
            db.add(image)
            db.flush()
        if image not in images:
            images.append(image)
    db.commit()
    return images


def call_model(db, job, path, model_call, sleep) -> ImageMetadata:
    for attempt in range(1, ATTEMPTS + 1):
        if calls_today(db) >= settings.daily_call_budget:
            raise BudgetExceeded("Daily call budget reached")
        tokens_in = tokens_out = 0
        try:
            text, tokens_in, tokens_out = model_call(path)
            return ImageMetadata.model_validate_json(text)
        except (httpx.HTTPError, ValidationError) as error:
            log.warning("attempt %s failed for %s: %s", attempt, path.name, error)
            if attempt == ATTEMPTS:
                raise
        finally:
            # every call is logged, including failed ones
            cost = (tokens_in * settings.price_input_per_m + tokens_out * settings.price_output_per_m) / 1e6
            db.add(AICall(job_id=job.id, kind="vision", model=settings.vision_model,
                          tokens=tokens_in + tokens_out, cost_usd=cost))
            db.commit()
            sleep(settings.seconds_between_calls)
        sleep(20 * attempt)  # backoff, also helps with rate limits


def save(db, image, meta: ImageMetadata):
    db.add(ImageMeta(image_id=image.id, subject=meta.subject.lower(), category=meta.category.lower(),
                     caption=meta.caption, confidence=meta.confidence,
                     flagged=meta.confidence < settings.min_confidence))
    for name in {a.strip().lower() for a in meta.attributes if a.strip()}:
        tag = db.scalar(select(Tag).where(Tag.name == name))
        if not tag:
            tag = Tag(name=name)
            db.add(tag)
            db.flush()
        db.add(ImageTag(image_id=image.id, tag_id=tag.id))


def run_job(db, job: Job, model_call=gemini.classify, sleep=time.sleep):
    images = register_images(db)
    job.status, job.total, job.done, job.error = "running", len(images), 0, None
    job.attempts += 1
    db.commit()
    failed = []
    try:
        for image in images:
            # already classified images are skipped, so re-running is safe
            if not db.scalar(select(ImageMeta.id).where(ImageMeta.image_id == image.id)):
                try:
                    save(db, image, call_model(db, job, Path(settings.image_dir) / image.path,
                                               model_call, sleep))
                except (httpx.HTTPError, ValidationError):
                    failed.append(image.path)
                    continue
            job.done += 1
            db.commit()
        job.status = "failed" if failed else "done"
        job.error = f"{len(failed)} image(s) failed: {', '.join(failed)}" if failed else None
    except BudgetExceeded as error:
        job.status, job.error = "failed", str(error)
    db.commit()
    if job.status == "failed":
        log.error("ALERT job %s failed: %s", job.id, job.error)
