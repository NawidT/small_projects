from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db = tmp_path / "nexloan.db"
    monkeypatch.setenv("NEXLOAN_DB", str(db))
    from app.seed import reset
    from app.main import app

    reset()
    with TestClient(app) as test_client:
        yield test_client
