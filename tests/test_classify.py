import json

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import AICall, Base, ImageMeta, Job
from app.services.classify import run_job


def setup(tmp_path, monkeypatch):
    (tmp_path / "a.jpg").write_bytes(b"one")
    monkeypatch.setattr(settings, "image_dir", str(tmp_path))
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    db = Session(engine)
    job = Job(type="classify", idempotency_key="k")
    db.add(job)
    db.commit()
    return db, job


def reply(confidence):
    body = {"subject": "Wolf", "category": "Animal", "attributes": ["grey"],
            "caption": "A wolf", "confidence": confidence}
    return lambda path: (json.dumps(body), 100, 20)


def test_low_confidence_is_flagged_and_rerun_is_safe(tmp_path, monkeypatch):
    db, job = setup(tmp_path, monkeypatch)
    for _ in range(2):
        run_job(db, job, reply(0.4), sleep=lambda s: None)
    assert job.status == "done"
    assert db.scalars(select(ImageMeta)).one().flagged
    assert len(db.scalars(select(AICall)).all()) == 1


def test_invalid_output_is_retried_then_failed(tmp_path, monkeypatch):
    db, job = setup(tmp_path, monkeypatch)
    run_job(db, job, lambda path: ("not json", 10, 1), sleep=lambda s: None)
    assert job.status == "failed"
    assert not db.scalars(select(ImageMeta)).all()
    assert len(db.scalars(select(AICall)).all()) == 3


def test_budget_stops_calls(tmp_path, monkeypatch):
    db, job = setup(tmp_path, monkeypatch)
    monkeypatch.setattr(settings, "daily_call_budget", 0)
    run_job(db, job, reply(0.9), sleep=lambda s: None)
    assert job.error == "Daily call budget reached"
