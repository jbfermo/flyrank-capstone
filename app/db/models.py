from datetime import datetime

from sqlalchemy import JSON, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Row:
    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[str] = mapped_column(default="default", index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)


class Image(Row, Base):
    __tablename__ = "images"
    path: Mapped[str]
    sha256: Mapped[str]
    __table_args__ = (UniqueConstraint("tenant_id", "sha256"),)


class ImageMeta(Row, Base):
    __tablename__ = "image_metadata"
    image_id: Mapped[int] = mapped_column(ForeignKey("images.id"), unique=True)
    subject: Mapped[str] = mapped_column(index=True)
    category: Mapped[str]
    caption: Mapped[str]
    confidence: Mapped[float]
    flagged: Mapped[bool]


class Tag(Row, Base):
    __tablename__ = "tags"
    name: Mapped[str]
    __table_args__ = (UniqueConstraint("tenant_id", "name"),)


class ImageTag(Row, Base):
    __tablename__ = "image_tags"
    image_id: Mapped[int] = mapped_column(ForeignKey("images.id"))
    tag_id: Mapped[int] = mapped_column(ForeignKey("tags.id"))
    __table_args__ = (UniqueConstraint("image_id", "tag_id"),)


class Post(Row, Base):
    __tablename__ = "posts"
    title: Mapped[str]
    body: Mapped[str]
    subject: Mapped[str | None]


class Embedding(Row, Base):
    __tablename__ = "embeddings"
    owner_type: Mapped[str]
    owner_id: Mapped[int]
    model: Mapped[str]
    vector: Mapped[list] = mapped_column(JSON)
    __table_args__ = (UniqueConstraint("owner_type", "owner_id", "model"),)


class Suggestion(Row, Base):
    __tablename__ = "suggestions"
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id"))
    image_id: Mapped[int] = mapped_column(ForeignKey("images.id"))
    score: Mapped[float]
    accepted: Mapped[bool]
    reasons: Mapped[list] = mapped_column(JSON)
    __table_args__ = (UniqueConstraint("post_id", "image_id"),)


class Review(Row, Base):
    __tablename__ = "reviews"
    suggestion_id: Mapped[int] = mapped_column(ForeignKey("suggestions.id"), unique=True)
    decision: Mapped[str]
    note: Mapped[str | None]


class Job(Row, Base):
    __tablename__ = "jobs"
    type: Mapped[str]
    status: Mapped[str] = mapped_column(default="queued", index=True)
    attempts: Mapped[int] = mapped_column(default=0)
    total: Mapped[int] = mapped_column(default=0)
    done: Mapped[int] = mapped_column(default=0)
    error: Mapped[str | None]
    idempotency_key: Mapped[str] = mapped_column(unique=True)


class AICall(Row, Base):
    __tablename__ = "ai_calls"
    job_id: Mapped[int | None] = mapped_column(ForeignKey("jobs.id"), index=True)
    kind: Mapped[str]
    model: Mapped[str]
    tokens: Mapped[int]
    cost_usd: Mapped[float]
