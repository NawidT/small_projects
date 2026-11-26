from concurrent.futures import ThreadPoolExecutor, as_completed

from fastapi.testclient import TestClient


def login(client, email: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": "neighborhood"})
    assert res.status_code == 200, res.text
    return res.json()["token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def item_by_name(client, token, name):
    res = client.get("/api/items", headers=auth(token))
    assert res.status_code == 200, res.text
    return next(row for row in res.json() if row["name"] == name)


def test_seed_hold_consumes_last_pressure_washer(client):
    token = login(client, "blair@nexloan.test")
    washer = item_by_name(client, token, "Pressure washer")
    assert washer["available"] == 0
    res = client.post("/api/holds", json={"item_id": washer["id"]}, headers=auth(token))
    assert res.status_code == 409


def test_member_cannot_read_someone_elses_loan(client):
    avery = login(client, "avery@nexloan.test")
    blair = login(client, "blair@nexloan.test")
    loans = client.get("/api/me/loans", headers=auth(avery))
    assert loans.status_code == 200, loans.text
    open_loan = next(row for row in loans.json() if row["returned_at"] is None)
    res = client.get(f"/api/loans/{open_loan['id']}", headers=auth(blair))
    assert res.status_code == 404
    listed = client.get("/api/me/loans", headers=auth(blair))
    assert listed.status_code == 200
    assert all(row["id"] != open_loan["id"] for row in listed.json())


def test_history_includes_returned_loans(client):
    blair = login(client, "blair@nexloan.test")
    loans = client.get("/api/me/loans", headers=auth(blair))
    assert loans.status_code == 200, loans.text
    names = [row["item_name"] for row in loans.json()]
    assert "Projector" in names
    assert loans.json()[0]["returned_at"] is not None


def test_checkout_hold_then_return(client):
    avery = login(client, "avery@nexloan.test")
    washer = item_by_name(client, avery, "Pressure washer")
    holds = client.get("/api/me/holds", headers=auth(avery))
    assert holds.status_code == 200, holds.text
    hold = next(row for row in holds.json() if row["item_id"] == washer["id"] and row["converted_loan_id"] is None)
    checkout = client.post(
        "/api/loans",
        json={"item_id": washer["id"], "hold_id": hold["id"]},
        headers=auth(avery),
    )
    assert checkout.status_code == 200, checkout.text
    loan_id = checkout.json()["id"]
    assert item_by_name(client, avery, "Pressure washer")["available"] == 0
    returned = client.post(f"/api/loans/{loan_id}/return", headers=auth(avery))
    assert returned.status_code == 200
    again = client.post(f"/api/loans/{loan_id}/return", headers=auth(avery))
    assert again.status_code == 200
    assert item_by_name(client, avery, "Pressure washer")["available"] == 1


def test_expired_hold_releases_inventory(client, monkeypatch):
    avery = login(client, "avery@nexloan.test")
    washer = item_by_name(client, avery, "Pressure washer")
    from app.db import connect

    conn = connect()
    conn.execute(
        "UPDATE holds SET expires_at = '2000-01-01T00:00:00Z' WHERE item_id = ?",
        (washer["id"],),
    )
    conn.close()
    assert item_by_name(client, avery, "Pressure washer")["available"] == 1
    blair = login(client, "blair@nexloan.test")
    res = client.post("/api/holds", json={"item_id": washer["id"]}, headers=auth(blair))
    assert res.status_code == 200, res.text


def test_staff_only_list(client):
    casey = login(client, "casey@nexloan.test")
    res = client.get("/api/staff/loans", headers=auth(casey))
    if res.status_code == 501:
        return
    assert res.status_code == 200, res.text
    assert len(res.json()) >= 2
    blair = login(client, "blair@nexloan.test")
    assert client.get("/api/staff/loans", headers=auth(blair)).status_code == 403


def test_last_copy_not_oversold(client):
    avery = login(client, "avery@nexloan.test")
    dslr = item_by_name(client, avery, "DSLR kit")
    assert dslr["available"] == 1

    tokens = [
        login(client, "avery@nexloan.test"),
        login(client, "blair@nexloan.test"),
    ]

    def attempt(token: str) -> int:
        inner = TestClient(client.app)
        res = inner.post("/api/loans", json={"item_id": dslr["id"]}, headers=auth(token))
        return res.status_code

    codes = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(attempt, tokens[i % 2]) for i in range(12)]
        for fut in as_completed(futures):
            codes.append(fut.result())

    assert codes.count(200) == 1, codes
    assert codes.count(409) == 11, codes
    assert item_by_name(client, avery, "DSLR kit")["available"] == 0


def test_idempotent_checkout_is_stretch(client):
    avery = login(client, "avery@nexloan.test")
    drill = item_by_name(client, avery, "Cordless drill")
    headers = {**auth(avery), "Idempotency-Key": "drill-once"}
    first = client.post("/api/loans", json={"item_id": drill["id"]}, headers=headers)
    second = client.post("/api/loans", json={"item_id": drill["id"]}, headers=headers)
    if first.status_code == 501:
        return
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert first.json()["id"] == second.json()["id"]
