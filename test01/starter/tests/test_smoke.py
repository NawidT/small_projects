def login(client, email="avery@nexloan.test"):
    res = client.post("/api/auth/login", json={"email": email, "password": "neighborhood"})
    assert res.status_code == 200, res.text
    return res.json()["token"]


def test_health(client):
    assert client.get("/api/health").json() == {"ok": True}


def test_login_and_catalog(client):
    token = login(client)
    res = client.get("/api/items", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    names = {row["name"] for row in res.json()}
    assert "Pressure washer" in names
    assert "Cordless drill" in names


def test_login_rejects_bad_password(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "avery@nexloan.test", "password": "wrong"},
    )
    assert res.status_code == 401


def test_items_require_auth(client):
    assert client.get("/api/items").status_code == 401
