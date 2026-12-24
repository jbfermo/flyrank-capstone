from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.db.models import AICall, ImageMeta, Job
from app.db.session import SessionLocal

app = FastAPI(title="Image Relevance Engine")


def get_db():
    with SessionLocal() as db:
        yield db


def job_view(job: Job) -> dict:
    return {k: getattr(job, k) for k in ("id", "status", "total", "done", "attempts", "error")}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/images/batch", status_code=202)
def start_batch(idempotency_key: str = Header(min_length=1, max_length=100), db=Depends(get_db)):
    query = select(Job).where(Job.idempotency_key == idempotency_key)
    job = db.scalar(query)
    if not job:
        job = Job(type="classify", idempotency_key=idempotency_key)
        db.add(job)
        try:
            db.commit()
        except IntegrityError:  # same key sent twice at once
            db.rollback()
            job = db.scalar(query)
    return job_view(job)


@app.get("/jobs/{job_id}")
def get_job(job_id: int, db=Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job_view(job)


@app.get("/images/metadata")
def metadata(db=Depends(get_db)):
    rows = db.scalars(select(ImageMeta).order_by(ImageMeta.image_id))
    return [{k: getattr(m, k) for k in ("image_id", "subject", "category", "caption",
                                        "confidence", "flagged")} for m in rows]


@app.get("/costs")
def costs(db=Depends(get_db)):
    calls = db.scalars(select(AICall).order_by(AICall.id)).all()
    total = db.scalar(select(func.coalesce(func.sum(AICall.cost_usd), 0)))
    return {"estimated_total_usd": total, "calls": [
        {k: getattr(c, k) for k in ("id", "job_id", "kind", "model", "tokens", "cost_usd", "created_at")}
        for c in calls]}
