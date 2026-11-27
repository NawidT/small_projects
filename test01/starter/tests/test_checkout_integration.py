"""Live HTTP integration tests against a real uvicorn process (not TestClient)."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _request(method: str, url: str, *, token: str | None = None, body: dict | None = None):
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as res:
            raw = res.read().decode()
            payload = json.loads(raw) if raw else None
            return res.status, payload
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            payload = json.loads(raw) if raw else {"detail": raw}
        except json.JSONDecodeError:
            payload = {"detail": raw}
        return exc.code, payload


@pytest.fixture(scope="module")
def live_server(tmp_path_factory):
    db = tmp_path_factory.mktemp("nexloan") / "nexloan.db"
    port = _free_port()
    env = os.environ.copy()
    env["NEXLOAN_DB"] = str(db)
    env["PYTHONPATH"] = str(BACKEND)
    seed = subprocess.run(
        [sys.executable, "-m", "app.seed"],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert seed.returncode == 0, seed.stderr
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base = f"http://127.0.0.1:{port}/api"
    deadline = time.time() + 15
    while time.time() < deadline:
        if proc.poll() is not None:
            out = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"uvicorn exited early:\n{out}")
        try:
            status, _ = _request("GET", f"{base}/health")
            if status == 200:
                break
        except Exception:
            time.sleep(0.1)
    else:
        proc.kill()
        raise RuntimeError("uvicorn did not become ready")
    yield base
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def _login(base: str, email: str) -> str:
    status, data = _request(
        "POST",
        f"{base}/auth/login",
        body={"email": email, "password": "neighborhood"},
    )
    assert status == 200, data
    return data["token"]


def test_direct_checkout_cordless_drill(live_server):
    """POST /api/loans without hold when copies remain."""
    token = _login(live_server, "blair@nexloan.test")
    status, loan = _request(
        "POST",
        f"{live_server}/loans",
        token=token,
        body={"item_id": 2},
    )
    assert status == 200, loan
    assert loan["item_id"] == 2
    assert loan["quantity"] == 1
    assert loan["returned_at"] is None
    assert loan["due_at"]


def test_checkout_from_seeded_hold(live_server):
    """Avery converts seeded pressure-washer hold via POST /api/loans with hold_id."""
    token = _login(live_server, "avery@nexloan.test")
    status, holds = _request("GET", f"{live_server}/me/holds", token=token)
    assert status == 200, holds
    active = [h for h in holds if h["item_id"] == 3 and h["converted_loan_id"] is None]
    assert active, "expected seeded pressure washer hold"
    hold = active[0]
    status, loan = _request(
        "POST",
        f"{live_server}/loans",
        token=token,
        body={"item_id": 3, "hold_id": hold["id"]},
    )
    assert status == 200, loan
    assert loan["item_id"] == 3
    assert loan["hold_id"] == hold["id"]


def test_hold_on_unavailable_item_rejected(live_server):
    """POST /api/holds returns 409 when no copies are available (circular saw is out)."""
    token = _login(live_server, "blair@nexloan.test")
    status, body = _request(
        "POST",
        f"{live_server}/holds",
        token=token,
        body={"item_id": 1},
    )
    assert status == 409, body
    assert "available" in body["detail"].lower() or "copies" in body["detail"].lower()


def test_checkout_unavailable_without_hold_rejected(live_server):
    """Direct POST /api/loans on fully loaned item returns 409."""
    token = _login(live_server, "blair@nexloan.test")
    status, body = _request(
        "POST",
        f"{live_server}/loans",
        token=token,
        body={"item_id": 1},
    )
    assert status == 409, body


def test_hold_then_checkout_projector(live_server):
    """Hold → checkout path for an available item (projector has free copies)."""
    token = _login(live_server, "blair@nexloan.test")
    status, hold = _request(
        "POST",
        f"{live_server}/holds",
        token=token,
        body={"item_id": 4, "quantity": 1},
    )
    assert status == 200, hold
    status, loan = _request(
        "POST",
        f"{live_server}/loans",
        token=token,
        body={"item_id": 4, "hold_id": hold["id"]},
    )
    assert status == 200, loan
    assert loan["hold_id"] == hold["id"]
    status, loans = _request("GET", f"{live_server}/me/loans", token=token)
    assert status == 200
    assert any(row["id"] == loan["id"] for row in loans)


def test_return_and_second_return_noop(live_server):
    """POST /api/loans/{id}/return soft-returns; second call is success no-op."""
    token = _login(live_server, "blair@nexloan.test")
    status, loan = _request(
        "POST",
        f"{live_server}/loans",
        token=token,
        body={"item_id": 6},
    )
    assert status == 200, loan
    status, once = _request(
        "POST",
        f"{live_server}/loans/{loan['id']}/return",
        token=token,
    )
    assert status == 200, once
    assert once["returned_at"]
    status, twice = _request(
        "POST",
        f"{live_server}/loans/{loan['id']}/return",
        token=token,
    )
    assert status == 200, twice
    assert twice["returned_at"] == once["returned_at"]
