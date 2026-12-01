import hashlib
import os
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    create_engine,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


def uid():
    return str(uuid4())


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Record:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=now, onupdate=now
    )


def fk(target):
    return mapped_column(ForeignKey(target, ondelete="CASCADE"), index=True)


class User(Record, Base):
    __tablename__ = "users"
    token_digest: Mapped[str] = mapped_column(String(64), unique=True)


class Document(Record, Base):
    __tablename__ = "documents"
    user_id: Mapped[str] = fk("users.id")
    name: Mapped[str] = mapped_column(String(180))
    title: Mapped[str] = mapped_column(String(180))
    summary: Mapped[str] = mapped_column(Text)
    sample: Mapped[bool]
    original: Mapped[bytes] = mapped_column(LargeBinary)


class DocumentSegment(Record, Base):
    __tablename__ = "document_segments"
    document_id: Mapped[str] = fk("documents.id")
    position: Mapped[int]
    page: Mapped[int | None]
    section: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)


class Presentation(Record, Base):
    __tablename__ = "presentations"
    user_id: Mapped[str] = fk("users.id")
    document_id: Mapped[str] = fk("documents.id")
    title: Mapped[str] = mapped_column(String(160))
    theme: Mapped[str] = mapped_column(String(32))
    audience: Mapped[str] = mapped_column(String(80))
    purpose: Mapped[str] = mapped_column(String(100))
    engine: Mapped[str] = mapped_column(String(80))
    revision: Mapped[int] = mapped_column(Integer, default=1)
    verification_version: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )


class Slide(Record, Base):
    __tablename__ = "slides"
    presentation_id: Mapped[str] = fk("presentations.id")
    position: Mapped[int]
    data: Mapped[dict] = mapped_column(JSON)


class Claim(Record, Base):
    __tablename__ = "claims"
    slide_id: Mapped[str] = fk("slides.id")
    text: Mapped[str] = mapped_column(Text)


class VerificationResult(Record, Base):
    __tablename__ = "verification_results"
    claim_id: Mapped[str] = fk("claims.id")
    segment_id: Mapped[str | None] = mapped_column(ForeignKey("document_segments.id"))
    status: Mapped[str] = mapped_column(String(32))
    excerpt: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)
    method: Mapped[str] = mapped_column(String(80))


class ExportJob(Record, Base):
    __tablename__ = "export_jobs"
    presentation_id: Mapped[str] = fk("presentations.id")
    revision: Mapped[int]
    size: Mapped[int]


url = os.getenv("DATABASE_URL", "sqlite:///./proofdeck.sqlite3")
for prefix in ("postgres://", "postgresql://"):
    if url.startswith(prefix):
        url = "postgresql+psycopg://" + url[len(prefix) :]
engine = create_engine(
    url,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
)
if url.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def sqlite_settings(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=10000")


Session = sessionmaker(engine, expire_on_commit=False)


def session_db():
    with Session() as session:
        yield session


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()
