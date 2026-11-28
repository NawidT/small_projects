def login(client, email="drew@padbook.test"):
    res = client.post("/api/auth/login", json={"email": email, "password": "trailhead"})
    assert res.status_code == 200, res.text
    return res.json()["token"]


def test_health(client):
    assert client.get("/api/health").json() == {"ok": True}


def test_login_and_pad_map(client):
    token = login(client)
    res = client.get("/api/pads", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    names = {row["name"] for row in res.json()}
    assert "RV pull-through" in names
    assert "Bike-in pad" in names


def test_login_rejects_bad_password(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "drew@padbook.test", "password": "wrong"},
    )
    assert res.status_code == 401


def test_pads_require_auth(client):
    assert client.get("/api/pads").status_code == 401
