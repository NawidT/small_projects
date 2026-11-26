from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .auth import create_session, get_current_user, public_user, require_staff, verify_password
from .db import get_db
from .inventory import item_to_dict
from .library import (
    create_hold as place_hold,
    create_loan as place_loan,
    get_loan_for_reader,
    idempotency_header,
    join_waitlist,
    list_my_holds,
    list_my_loans,
    list_staff_loans,
    loan_to_dict,
    return_loan as mark_returned,
)
from .schemas import HoldIn, LoanIn, LoginIn

app = FastAPI(title="NexLoan", docs_url=None, redoc_url=None)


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


@app.get("/api/items")
def list_items(user=Depends(get_current_user), conn=Depends(get_db)):
    rows = conn.execute("SELECT * FROM items ORDER BY name").fetchall()
    return [item_to_dict(conn, row) for row in rows]


@app.post("/api/holds")
def create_hold(body: HoldIn, user=Depends(get_current_user), conn=Depends(get_db)):
    return place_hold(conn, user, body.item_id, body.quantity)


@app.get("/api/me/holds")
def my_holds(user=Depends(get_current_user), conn=Depends(get_db)):
    return list_my_holds(conn, user)


@app.post("/api/loans")
def create_loan(
    body: LoanIn,
    user=Depends(get_current_user),
    conn=Depends(get_db),
    idempotency_key: str | None = Depends(idempotency_header),
):
    return place_loan(conn, user, body.item_id, body.quantity, body.hold_id, idempotency_key)


@app.get("/api/me/loans")
def my_loans(user=Depends(get_current_user), conn=Depends(get_db)):
    return list_my_loans(conn, user)


@app.get("/api/loans/{loan_id}")
def get_loan(loan_id: int, user=Depends(get_current_user), conn=Depends(get_db)):
    return loan_to_dict(conn, get_loan_for_reader(conn, loan_id, user))


@app.post("/api/loans/{loan_id}/return")
def return_loan(loan_id: int, user=Depends(get_current_user), conn=Depends(get_db)):
    return mark_returned(conn, user, loan_id)


@app.get("/api/staff/loans")
def staff_loans(user=Depends(require_staff), conn=Depends(get_db)):
    return list_staff_loans(conn)


@app.post("/api/items/{item_id}/waitlist")
def waitlist(item_id: int, user=Depends(get_current_user), conn=Depends(get_db)):
    return join_waitlist(conn, user, item_id)


FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/", StaticFiles(directory=str(FRONTEND), html=True), name="frontend")
