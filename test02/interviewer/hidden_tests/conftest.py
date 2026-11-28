from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("PADBOOK_DB", str(tmp_path / "padbook.db"))
    from app.seed import reset
    from app.main import app

    reset()
    with TestClient(app) as test_client:
        yield test_client
