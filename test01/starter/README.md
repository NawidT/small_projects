# NexLoan

This is the candidate package for the NexLoan interview. Read the brief in this file, then the code.

AI tools are expected. You will need to explain every line you ship.

**Time box:** 90 minutes live, or 4 hours take-home.

**Stack (do not change):** Python 3.11+, FastAPI, stdlib `sqlite3` (no ORM), the existing HTML/JS frontend (`fetch` only).

---

## Product

NexLoan is a neighborhood tool library. Seeded users:

| Email | Password | Role |
| --- | --- | --- |
| `avery@nexloan.test` | `neighborhood` | member |
| `blair@nexloan.test` | `neighborhood` | member |
| `casey@nexloan.test` | `neighborhood` | staff |

### Rules

1. A member can **hold** copies of an item for **10 minutes**. Expired holds must not consume inventory.
2. **Available copies** = `total_quantity` − unreturned loan copies − unexpired hold copies.
3. **Checkout** converts a hold you own into a loan, or loans directly if copies remain. Due date is now + `loan_days`. Quantity defaults to 1.
4. **Return** is allowed for the owner or for staff. A second return succeeds and changes nothing.
5. Members see **only their own** holds and loans. Guessing another id returns `404`. Staff can list all loans.
6. Concurrent checkout of the last copy: **one** `200`, the rest `409`.
7. `GET /api/me/loans` includes history, newest first.

Read `backend/app/seed.py` before you trust catalog numbers. There is already an inventory helper under `backend/app/inventory.py` used by an internal recount comment. Reuse it only if it matches the rules.

### Must-have

Login → honest catalog → hold → checkout → my loans (including past) → return → Blair cannot read Avery's loan. Last-copy race does not oversell.

### Stretch

Waitlist FIFO (a return opens a 10-minute hold for the next person), staff force-return UI, `Idempotency-Key` on `POST /api/loans`, honor `NEXLOAN_NOW` for a frozen clock.

Cut stretch if the must-have loop is not done.

---

## API

Base: `http://127.0.0.1:8000/api`  
Auth: `Authorization: Bearer <token>` except `/health` and `/auth/login`.

| Method | Path | Starter |
| --- | --- | --- |
| `GET` | `/health` | done |
| `POST` | `/auth/login` | done |
| `GET` | `/items` | done |
| `POST` | `/holds` | 501 |
| `GET` | `/me/holds` | 501 |
| `POST` | `/loans` | 501 |
| `GET` | `/me/loans` | 501 |
| `POST` | `/loans/{id}/return` | 501 |
| `GET` | `/loans/{id}` | 501 |
| `GET` | `/staff/loans` | 501 |
| `POST` | `/items/{id}/waitlist` | 501 stretch |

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

Take-home submission: zip this directory. You do not need to include `nexloan.db` or `.venv`.
