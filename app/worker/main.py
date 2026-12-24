import logging
import time

from sqlalchemy import select, update

from app.config import settings
from app.db.models import Job
from app.db.session import SessionLocal
from app.services.classify import run_job
from app.services.embed import run_embed_job

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)


def main():
    if not settings.gemini_api_key:
        raise SystemExit("GEMINI_API_KEY is missing from .env")
    with SessionLocal() as db:  # resume jobs interrupted by a restart (single worker)
        db.execute(update(Job).where(Job.status == "running").values(status="queued"))
        db.commit()
    logging.info("worker ready")
    while True:
        with SessionLocal() as db:
            job = db.scalar(select(Job).where(Job.status == "queued").order_by(Job.id).limit(1))
            if job:
                try:
                    (run_embed_job if job.type == "embed" else run_job)(db, job)
                    logging.info("job %s %s: %s/%s", job.id, job.status, job.done, job.total)
                except Exception as error:
                    logging.exception("ALERT job %s crashed", job.id)
                    db.rollback()
                    job = db.get(Job, job.id)
                    job.status, job.error = "failed", type(error).__name__
                    db.commit()
        time.sleep(3)


if __name__ == "__main__":
    main()
