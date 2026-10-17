"""Shared test fixtures: isolated in-memory-style SQLite DB + authed client."""

import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["DATABASE_URL"] = "sqlite:///./test_talentos.db"
# Deterministic, offline tests: never call a live AI provider (a developer's
# .env may point at Ollama/OpenAI; env vars take precedence over .env).
os.environ["AI_PROVIDER"] = "local"
os.environ["TALENTOS_TIER"] = "enterprise"

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    if os.path.exists("test_talentos.db"):
        os.remove("test_talentos.db")
    with TestClient(app) as c:  # triggers startup (create_all + seed)
        yield c
    # Windows: engine may still hold the file — dispose first, ignore failures
    try:
        from app.core.database import engine

        engine.dispose()
        if os.path.exists("test_talentos.db"):
            os.remove("test_talentos.db")
    except OSError:
        pass


@pytest.fixture(scope="session")
def auth(client):
    res = client.post(
        "/api/auth/login-json",
        json={"email": "demo@talentos.ai", "password": "demo1234"},
    )
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
