from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.db.models import AICall, ImageMeta, Job, Post
from app.db.session import SessionLocal
from app.services.match import NotReady, judge, record, suggest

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
    return queue_job(db, "classify", idempotency_key)


@app.post("/embeddings/batch", status_code=202)
def start_embeddings(idempotency_key: str = Header(min_length=1, max_length=100), db=Depends(get_db)):
    return queue_job(db, "embed", idempotency_key)


def queue_job(db, job_type: str, idempotency_key: str) -> dict:
    query = select(Job).where(Job.idempotency_key == idempotency_key)
    job = db.scalar(query)
    if not job:
        job = Job(type=job_type, idempotency_key=idempotency_key)
        db.add(job)
        try:
            db.commit()
        except IntegrityError:  # same key sent twice at once
            db.rollback()
            job = db.scalar(query)
    if job.type != job_type:
        raise HTTPException(409, "Idempotency key already used for another job type")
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


class NewPost(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=5000)
    subject: str | None = Field(default=None, max_length=100)


class Candidate(BaseModel):
    image_id: int


def find_post(db, post_id: int) -> Post:
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(404, "Post not found")
    return post


@app.post("/posts", status_code=201)
def create_post(data: NewPost, db=Depends(get_db)):
    post = Post(**data.model_dump())
    db.add(post)
    db.commit()
    return {"id": post.id}


@app.get("/posts")
def list_posts(db=Depends(get_db)):
    return [{"id": p.id, "title": p.title, "subject": p.subject}
            for p in db.scalars(select(Post).order_by(Post.id))]


@app.get("/posts/{post_id}/images")
def post_images(post_id: int, db=Depends(get_db)):
    try:
        return suggest(db, find_post(db, post_id))
    except NotReady as error:
        raise HTTPException(409, str(error))


@app.post("/posts/{post_id}/check")
def check_image(post_id: int, candidate: Candidate, db=Depends(get_db)):
    post = find_post(db, post_id)
    try:
        results = judge(db, post)
    except NotReady as error:
        raise HTTPException(409, str(error))
    match = next((r for r in results if r["image_id"] == candidate.image_id), None)
    if not match:
        raise HTTPException(404, "Image not found or not embedded")
    response = record(db, post.id, match)
    db.commit()
    return response
