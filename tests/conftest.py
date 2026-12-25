import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("SESSION_SECRET", "test-secret-key")

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def client(tmp_path: Path):
    db_path = tmp_path / "test.db"
    settings = Settings(
        database_url=f"sqlite:///{db_path}",
        session_secret="test-secret-key",
        env="development",
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client
