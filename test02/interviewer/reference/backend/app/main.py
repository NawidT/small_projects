from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .auth import create_session, get_current_user, public_user, require_staff, verify_password
from .booking import (
    create_hold as place_hold,
    create_stay as place_stay,
    depart_stay as mark_departed,
    get_stay_for_reader,
    idempotency_header,
    join_waitlist,
    list_my_holds,
    list_my_stays,
    list_staff_stays,
    stay_to_dict,
)
from .db import get_db
from .inventory import pad_to_dict
from .schemas import HoldIn, LoginIn, StayIn

app = FastAPI(title="PadBook", docs_url=None, redoc_url=None)


@app.exception_handler(HTTPException)
async def http_error(_request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/auth/login")
def login(body: LoginIn, conn=Depends(get_db)):
    row = conn.execute(
        "SELECT * FROM users WHERE email = ?",
        (body.email.strip().lower(),),
    ).fetchone()
    if row is None or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_session(conn, row["id"])
    return {"token": token, "user": public_user(row)}


@app.get("/api/pads")
def list_pads(user=Depends(get_current_user), conn=Depends(get_db)):
    rows = conn.execute("SELECT * FROM pads ORDER BY name").fetchall()
    return [pad_to_dict(conn, row) for row in rows]


@app.post("/api/holds")
def create_hold(body: HoldIn, user=Depends(get_current_user), conn=Depends(get_db)):
    return place_hold(conn, user, body.pad_id, body.quantity)


@app.get("/api/me/holds")
def my_holds(user=Depends(get_current_user), conn=Depends(get_db)):
    return list_my_holds(conn, user)


@app.post("/api/stays")
def create_stay(
    body: StayIn,
    user=Depends(get_current_user),
    conn=Depends(get_db),
    idempotency_key: str | None = Depends(idempotency_header),
):
    return place_stay(conn, user, body.pad_id, body.quantity, body.hold_id, idempotency_key)


@app.get("/api/me/stays")
def my_stays(user=Depends(get_current_user), conn=Depends(get_db)):
    return list_my_stays(conn, user)


@app.get("/api/stays/{stay_id}")
def get_stay(stay_id: int, user=Depends(get_current_user), conn=Depends(get_db)):
    return stay_to_dict(conn, get_stay_for_reader(conn, stay_id, user))


@app.post("/api/stays/{stay_id}/depart")
def depart_stay(stay_id: int, user=Depends(get_current_user), conn=Depends(get_db)):
    return mark_departed(conn, user, stay_id)


@app.get("/api/staff/stays")
def staff_stays(user=Depends(require_staff), conn=Depends(get_db)):
    return list_staff_stays(conn)


@app.post("/api/pads/{pad_id}/waitlist")
def waitlist(pad_id: int, user=Depends(get_current_user), conn=Depends(get_db)):
    return join_waitlist(conn, user, pad_id)


FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/", StaticFiles(directory=str(FRONTEND), html=True), name="frontend")
