from concurrent.futures import ThreadPoolExecutor, as_completed

from fastapi.testclient import TestClient


def login(client, email: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": "trailhead"})
    assert res.status_code == 200, res.text
    return res.json()["token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def pad_by_name(client, token, name):
    res = client.get("/api/pads", headers=auth(token))
    assert res.status_code == 200, res.text
    return next(row for row in res.json() if row["name"] == name)


def test_seed_hold_consumes_last_rv_pull_through(client):
    token = login(client, "ellis@padbook.test")
    rv = pad_by_name(client, token, "RV pull-through")
    assert rv["available"] == 0
    res = client.post("/api/holds", json={"pad_id": rv["id"]}, headers=auth(token))
    assert res.status_code == 409


def test_member_cannot_read_someone_elses_stay(client):
    drew = login(client, "drew@padbook.test")
    ellis = login(client, "ellis@padbook.test")
    stays = client.get("/api/me/stays", headers=auth(drew))
    assert stays.status_code == 200, stays.text
    open_stay = next(row for row in stays.json() if row["departed_at"] is None)
    res = client.get(f"/api/stays/{open_stay['id']}", headers=auth(ellis))
    assert res.status_code == 404
    listed = client.get("/api/me/stays", headers=auth(ellis))
    assert listed.status_code == 200
    assert all(row["id"] != open_stay["id"] for row in listed.json())


def test_history_includes_departed_stays(client):
    ellis = login(client, "ellis@padbook.test")
    stays = client.get("/api/me/stays", headers=auth(ellis))
    assert stays.status_code == 200, stays.text
    names = [row["pad_name"] for row in stays.json()]
    assert "Group site" in names
    assert stays.json()[0]["departed_at"] is not None


def test_claim_hold_then_depart(client):
    drew = login(client, "drew@padbook.test")
    rv = pad_by_name(client, drew, "RV pull-through")
    holds = client.get("/api/me/holds", headers=auth(drew))
    assert holds.status_code == 200, holds.text
    hold = next(
        row
        for row in holds.json()
        if row["pad_id"] == rv["id"] and row["converted_stay_id"] is None
    )
    claim = client.post(
        "/api/stays",
        json={"pad_id": rv["id"], "hold_id": hold["id"]},
        headers=auth(drew),
    )
    assert claim.status_code == 200, claim.text
    stay_id = claim.json()["id"]
    assert pad_by_name(client, drew, "RV pull-through")["available"] == 0
    departed = client.post(f"/api/stays/{stay_id}/depart", headers=auth(drew))
    assert departed.status_code == 200
    again = client.post(f"/api/stays/{stay_id}/depart", headers=auth(drew))
    assert again.status_code == 200
    assert pad_by_name(client, drew, "RV pull-through")["available"] == 1


def test_expired_hold_releases_inventory(client, monkeypatch):
    drew = login(client, "drew@padbook.test")
    rv = pad_by_name(client, drew, "RV pull-through")
    from app.db import connect

    conn = connect()
    conn.execute(
        "UPDATE holds SET expires_at = '2000-01-01T00:00:00Z' WHERE pad_id = ?",
        (rv["id"],),
    )
    conn.close()
    assert pad_by_name(client, drew, "RV pull-through")["available"] == 1
    ellis = login(client, "ellis@padbook.test")
    res = client.post("/api/holds", json={"pad_id": rv["id"]}, headers=auth(ellis))
    assert res.status_code == 200, res.text


def test_staff_only_list(client):
    finn = login(client, "finn@padbook.test")
    res = client.get("/api/staff/stays", headers=auth(finn))
    if res.status_code == 501:
        return
    assert res.status_code == 200, res.text
    assert len(res.json()) >= 2
    ellis = login(client, "ellis@padbook.test")
    assert client.get("/api/staff/stays", headers=auth(ellis)).status_code == 403


def test_last_pad_not_double_booked(client):
    drew = login(client, "drew@padbook.test")
    accessible = pad_by_name(client, drew, "Accessible pad")
    assert accessible["available"] == 1

    tokens = [
        login(client, "drew@padbook.test"),
        login(client, "ellis@padbook.test"),
    ]

    def attempt(token: str) -> int:
        inner = TestClient(client.app)
        res = inner.post("/api/stays", json={"pad_id": accessible["id"]}, headers=auth(token))
        return res.status_code

    codes = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(attempt, tokens[i % 2]) for i in range(12)]
        for fut in as_completed(futures):
            codes.append(fut.result())

    assert codes.count(200) == 1, codes
    assert codes.count(409) == 11, codes
    assert pad_by_name(client, drew, "Accessible pad")["available"] == 0


def test_idempotent_claim_is_stretch(client):
    drew = login(client, "drew@padbook.test")
    bike = pad_by_name(client, drew, "Bike-in pad")
    headers = {**auth(drew), "Idempotency-Key": "bike-once"}
    first = client.post("/api/stays", json={"pad_id": bike["id"]}, headers=headers)
    second = client.post("/api/stays", json={"pad_id": bike["id"]}, headers=headers)
    if first.status_code == 501:
        return
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert first.json()["id"] == second.json()["id"]
