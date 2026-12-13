import os
from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DEFAULT_DATABASE_URL = "sqlite:///./math_app.db"


class Base(DeclarativeBase):
    pass


def get_database_url() -> str:
    return os.environ.get("MATH_APP_DATABASE_URL", DEFAULT_DATABASE_URL)


@lru_cache(maxsize=8)
def get_engine_for_url(url: str) -> Engine:
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True)


def get_engine() -> Engine:
    return get_engine_for_url(get_database_url())


def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine(), future=True)


def init_db() -> None:
    # Ensure models are imported before metadata creation.
    from math_app.db import models as _models  # noqa: F401

    Base.metadata.create_all(bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    session_local = get_session_factory()
    db = session_local()
    try:
        yield db
    finally:
        db.close()
