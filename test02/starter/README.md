# PadBook

This is the candidate package for the PadBook interview. Read the brief in this file, then the code.

AI tools are expected. You will need to explain every line you ship.

**Time box:** 90 minutes live, or 4 hours take-home.

**Stack (do not change):** Python 3.11+, FastAPI, stdlib `sqlite3` (no ORM), the existing HTML/JS frontend (`fetch` only).

---

## Product

PadBook is a trailhead overnight pad reservation system. Seeded users:

| Email | Password | Role |
| --- | --- | --- |
| `drew@padbook.test` | `trailhead` | member |
| `ellis@padbook.test` | `trailhead` | member |
| `finn@padbook.test` | `trailhead` | staff (ranger) |

### Rules

1. A member can **hold** pads of a type for **15 minutes**. Expired holds must not consume inventory.
2. **Available pads** = `total_quantity` − open stay pads − unexpired hold pads.
3. **Claim** converts a hold you own into a stay, or claims directly if pads remain. Due date is now + `stay_nights`. Quantity defaults to 1.
4. **Depart** is allowed for the owner or for staff. A second depart succeeds and changes nothing.
5. Members see **only their own** holds and stays. Guessing another id returns `404`. Staff can list all stays.
6. Concurrent claim of the last pad: **one** `200`, the rest `409`.
7. `GET /api/me/stays` includes history, newest first.

Read `backend/app/seed.py` before you trust pad map numbers. There is already an availability helper under `backend/app/inventory.py`. Reuse it only if it matches the rules.

### Must-have

Login → honest pad map → hold → claim → my stays (including past) → depart → Ellis cannot read Drew's stay. Last-pad race does not double-book.

### Stretch

Waitlist FIFO (a depart opens a 15-minute hold for the next person), ranger force-depart UI, `Idempotency-Key` on `POST /api/stays`, honor `PADBOOK_NOW` for a frozen clock.

Cut stretch if the must-have loop is not done.

---

## API

Base: `http://127.0.0.1:8000/api`  
Auth: `Authorization: Bearer <token>` except `/health` and `/auth/login`.

| Method | Path | Starter |
| --- | --- | --- |
| `GET` | `/health` | done |
| `POST` | `/auth/login` | done |
| `GET` | `/pads` | done |
| `POST` | `/holds` | 501 |
| `GET` | `/me/holds` | 501 |
| `POST` | `/stays` | 501 |
| `GET` | `/me/stays` | 501 |
| `POST` | `/stays/{id}/depart` | 501 |
| `GET` | `/stays/{id}` | 501 |
| `GET` | `/staff/stays` | 501 |
| `POST` | `/pads/{id}/waitlist` | 501 stretch |

Errors: `{ "detail": "..." }`. Timestamps: UTC ISO-8601 ending in `Z`.

---

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make reset-db
make dev
```

Open `http://127.0.0.1:8000`. Then `make test`.

---

## Evaluation

We run the UI and a private test file. We care that the loop is correct, that you did not blindly trust existing helpers, and that you can explain what the model changed. Fill in `AI_USAGE.md` for a take-home. Updating `AGENTS.md` is encouraged.

Take-home submission: zip this directory. You do not need to include `padbook.db` or `.venv`.
