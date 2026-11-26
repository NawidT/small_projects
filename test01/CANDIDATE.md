# NexLoan candidate brief

You are building **NexLoan**, a neighborhood tool library. People in a small community share expensive tools: a circular saw, a few drills, a pressure washer, a projector.

AI tools are expected. Cursor, Copilot, Claude Code, ChatGPT, or anything else you already use is fine. You will be asked to explain every line you ship, including lines a model wrote.

**Time box:** 90 minutes of building in a live session, or 4 hours if this is a take-home. It is better to ship one correct loop than five half-wired endpoints.

**Stack constraints (do not change these):**

- Backend: Python 3.11+, FastAPI, stdlib `sqlite3` only (no ORM, no Redis, no extra database)
- Frontend: the HTML/CSS/JS already in `frontend/` — `fetch`, no React/Vue, no CSS framework
- Validation: Pydantic is already a FastAPI dependency; use it

---

## Product

NexLoan has three seeded people:

| Email | Password | Role |
| --- | --- | --- |
| `avery@nexloan.test` | `neighborhood` | member |
| `blair@nexloan.test` | `neighborhood` | member |
| `casey@nexloan.test` | `neighborhood` | staff |

Log in, then work as those users. You do not need registration.

### Rules the system has to enforce

1. **Holds.** A member can hold a quantity of an item for **10 minutes**. A hold is a reservation, not a loan. If they do not check it out before `expires_at`, the hold is dead and must not consume inventory.
2. **Availability.** Copies remaining = `total_quantity` minus copies on **unreturned loans** minus copies on **unexpired holds**. A hold and a loan both make those copies unavailable to everyone else.
3. **Checkout.** Checking out converts a hold you own into a loan, or (if you prefer) creates a loan directly when copies remain. Loan length is `loan_days` on the item. Quantity defaults to 1 if the client omits it.
4. **Return.** The owner of a loan, or any staff user, can return it. A second return is a no-op success, not an error.
5. **Isolation.** A member may list and fetch **only their own** holds and loans. They must get `404` (not `403`) if they guess another member's id — do not advertise that the row exists. Staff may list all loans.
6. **No oversell.** If two members try to take the last copy at the same time, exactly one request succeeds. The other gets `409`.
7. **History.** `GET /api/me/loans` returns current *and* past loans for the caller, newest first. The UI should let someone look at what they borrowed earlier.

The seed database already has a story in it. Read `backend/app/seed.py` before you trust the catalog numbers.

### Must-have (this is the bar)

A person can log in, see the catalog with honest availability, hold an item, check it out, see it on **My loans**, return it, and **not** see another member's loans. Two concurrent checkouts of a last copy must not both succeed.

Login and `GET /api/items` already exist so you have an anchor. Everything else in the API is stubbed with `501`.

### Stretch (only if the must-have loop works)

- Waitlist: when an item has zero copies, a member can join a FIFO queue; a return creates a fresh 10-minute hold for the person at the front
- Staff page: Casey can see every open loan and force-return
- `Idempotency-Key` header on `POST /api/loans` so a retried checkout does not create two loans
- Clock freeze: honor `NEXLOAN_NOW` (ISO-8601 UTC) so expiry can be tested without sleeping

Cutting stretch is expected. A working hold → loan → return path beats an unfinished waitlist.

---

## API contract

Base URL: `http://127.0.0.1:8000/api`

All endpoints except `GET /health` and `POST /auth/login` require `Authorization: Bearer <token>`.

| Method | Path | Status in starter | Notes |
| --- | --- | --- | --- |
| `GET` | `/health` | done | `{ "ok": true }` |
| `POST` | `/auth/login` | done | `{ "email", "password" }` → `{ "token", "user" }` |
| `GET` | `/items` | done | Catalog. `available` must follow the rules above. |
| `POST` | `/holds` | 501 | `{ "item_id", "quantity?" }` → hold |
| `GET` | `/me/holds` | 501 | Caller's holds, including expired, newest first |
| `POST` | `/loans` | 501 | `{ "item_id", "hold_id?", "quantity?" }` |
| `GET` | `/me/loans` | 501 | Caller's loans, including returned |
| `POST` | `/loans/{id}/return` | 501 | Return |
| `GET` | `/loans/{id}` | 501 | Single loan; isolation still applies |
| `GET` | `/staff/loans` | 501 | Staff only; `403` for members |
| `POST` | `/items/{id}/waitlist` | 501 | Stretch |

JSON field names are snake_case. Timestamps are UTC ISO-8601 with a `Z` suffix.

Error shape: `{ "detail": "..." }` with the obvious status codes (`401`, `403`, `404`, `409`, `422`).

---

## How to run

From `starter/` (in this repo that is `test01/starter/`):

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make reset-db
make dev
```

Open `http://127.0.0.1:8000`. Smoke tests:

```bash
make test
```

---

## How we evaluate

We will run your server, click through the app, and also run a private test file you do not have. We look at:

1. **Does the loop work?** Hold, checkout, isolation, no oversell, expired holds release inventory.
2. **Did you catch bad helpers?** There is existing inventory code in the repo. It may or may not match the product rules. Do not assume it is right because it is already here.
3. **How you used AI.** Take-home: fill in `AI_USAGE.md`. Live: we will ask what you delegated, what you rejected, and what you would change for production.
4. **Judgment under a time box.** Scope cuts are fine. Silent oversell, leaked loans, or a UI that cannot complete a checkout are not.

Write conventions you want an agent to follow in `AGENTS.md` if that helps you. That file is part of the signal, not busywork.

---

## Submission

Live: leave the server running and walk us through the demo as Avery, then as Blair.

Take-home: zip the `starter/` directory (including `nexloan.db` is unnecessary; we re-seed). Keep `AI_USAGE.md`. Do not add dependencies that violate the stack constraints.
