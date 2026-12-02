from secrets import token_hex

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.core.config import AuthSettings, get_auth_settings
from app.database.base import Base
from app.database.connection import get_db
from app.main import app


@pytest.fixture
def api_database(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{(tmp_path / 'api.db').as_posix()}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    settings = AuthSettings(
        secret_key=token_hex(32), jwt_algorithm="HS256", access_token_expire_minutes=30
    )

    def get_test_db():
        with Session(engine, expire_on_commit=False) as db:
            yield db

    monkeypatch.setitem(app.dependency_overrides, get_db, get_test_db)
    monkeypatch.setitem(app.dependency_overrides, get_auth_settings, lambda: settings)
    try:
        yield engine, settings
    finally:
        engine.dispose()
