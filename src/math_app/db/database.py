import os
from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DEFAULT_DATABASE_URL = "sqlite:///./math_app.db"


class Base(DeclarativeBase):
    pass


def get_database_url() -> str:
    url = os.environ.get("MATH_APP_DATABASE_URL", DEFAULT_DATABASE_URL).strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


@lru_cache(maxsize=8)
def get_engine_for_url(url: str) -> Engine:
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True, future=True)


def get_engine() -> Engine:
    return get_engine_for_url(get_database_url())


def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine(), future=True)


def init_db() -> None:
    # Ensure models are imported before metadata creation.
    from math_app.db import models as _models  # noqa: F401

    engine = get_engine()
    Base.metadata.create_all(bind=engine)

    # Lightweight additive SQLite column migration for existing local databases.
    if engine.dialect.name == "sqlite":
        inspector = inspect(engine)
        with engine.begin() as conn:
            if inspector.has_table("topic_progress"):
                cols = {c["name"] for c in inspector.get_columns("topic_progress")}
                if "review_interval_days" not in cols:
                    conn.execute(text("ALTER TABLE topic_progress ADD COLUMN review_interval_days INTEGER DEFAULT 3"))
                if "next_review_at" not in cols:
                    conn.execute(text("ALTER TABLE topic_progress ADD COLUMN next_review_at DATETIME"))
            if inspector.has_table("active_practice_questions"):
                cols = {c["name"] for c in inspector.get_columns("active_practice_questions")}
                if "mode" not in cols:
                    conn.execute(text("ALTER TABLE active_practice_questions ADD COLUMN mode VARCHAR(16) DEFAULT 'practice'"))


def get_db() -> Generator[Session, None, None]:
    session_local = get_session_factory()
    db = session_local()
    try:
        yield db
    finally:
        db.close()
