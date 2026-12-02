import os
from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import URL, create_engine, make_url
from sqlalchemy.orm import Session, sessionmaker


def get_database_url() -> URL:
    value = os.environ.get("DATABASE_URL", "").strip()
    if not value:
        raise RuntimeError("DATABASE_URL must be set in the environment.")

    if value.startswith("postgres://"):
        value = value.replace("postgres://", "postgresql://", 1)
    url = make_url(value)
    if url.drivername == "postgresql":
        return url.set(drivername="postgresql+psycopg")
    return url


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    engine = create_engine(get_database_url(), pool_pre_ping=True)
    return sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Provide a request-scoped session. Services own transaction commits."""
    with get_session_factory()() as session:
        yield session
