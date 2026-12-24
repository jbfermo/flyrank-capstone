from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Base, Image, ImageMeta, Job, Post
from app.services.embed import run_embed_job
from app.services.match import suggest


def library(subjects, post_subject):
    db = Session(create_engine("sqlite://"))
    Base.metadata.create_all(db.get_bind())
    for i, subject in enumerate(subjects, 1):
        db.add(Image(id=i, path=f"{i}.jpg", sha256=str(i)))
        db.add(ImageMeta(image_id=i, subject=subject, category="animal", caption=subject,
                         confidence=0.99, flagged=False))
    post = Post(title="t", body="b", subject=post_subject)
    job = Job(type="embed", idempotency_key="k")
    db.add_all([post, job])
    db.commit()
    run_embed_job(db, job, lambda text: [1.0, 0.0], sleep=lambda s: None)
    assert job.status == "done"
    return db, post


def test_fox_matches_and_wolf_is_refused():
    db, post = library(["wolf", "red fox"], "Vulpes vulpes")
    result = suggest(db, post)
    assert [r["subject"] for r in result["suggestions"]] == ["red fox"]
    assert "Subject mismatch" in result["rejected"][0]["reasons"][0]
    assert suggest(db, post)["suggestions"][0]["suggestion_id"] == result["suggestions"][0]["suggestion_id"]


def test_no_confident_match():
    db, post = library(["wolf"], "penguin")
    result = suggest(db, post)
    assert result["result"] == "no confident match"
    assert result["rejected"][0]["reasons"]
