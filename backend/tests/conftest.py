"""Tests run against an isolated temp database and storage (never touches your data)."""
import os
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="sdf_test_")
os.environ.update({"DATA_MODE": "demo", "DETECTION_MODE": "mock", "DATABASE_URL": f"sqlite:///{_tmp}/test.db",
                   "DATA_ROOT": f"{_tmp}/demo", "UPLOAD_DIRECTORY": f"{_tmp}/uploads", "REPORT_DIRECTORY": f"{_tmp}/reports",
                   "DEMO_USER_EMAIL": "demo@test.local", "DEMO_USER_PASSWORD": "test-pass-123"})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.app.main import app  # noqa: E402
from backend import seed  # noqa: E402


@pytest.fixture(scope="session")
def client():
    # seed a small, fast dataset
    from backend import demo_data
    orig = demo_data.generate
    demo_data.generate = lambda n=6: orig(6)
    seed.demo_data.generate = demo_data.generate
    assert seed.main() == 0
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def auth(client):
    r = client.post("/api/v1/auth/login", json={"email": "demo@test.local", "password": "test-pass-123"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['data']['access_token']}"}


@pytest.fixture()
def demo_image_bytes():
    from backend.app.core.config import get_settings
    return (get_settings().data_root_path / "images" / "demo_001.jpg").read_bytes()
