import json
from pathlib import Path

from sqlalchemy import select

from app.db.models import Post
from app.db.session import SessionLocal

with SessionLocal() as db:
    added = 0
    for item in json.loads(Path("data/posts.json").read_text(encoding="utf-8")):
        if not db.scalar(select(Post.id).where(Post.title == item["title"])):
            db.add(Post(title=item["title"], body=item["body"], subject=item.get("subject")))
            db.flush()
            added += 1
    db.commit()
    print(added, "posts added")
