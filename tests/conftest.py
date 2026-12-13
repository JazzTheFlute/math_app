from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from math_app.db.database import get_engine_for_url, init_db
from math_app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    db_file = tmp_path / "test_math_app.db"
    monkeypatch.setenv("MATH_APP_DATABASE_URL", f"sqlite:///{db_file}")
    get_engine_for_url.cache_clear()
    init_db()
    with TestClient(app) as test_client:
        yield test_client
    get_engine_for_url.cache_clear()
