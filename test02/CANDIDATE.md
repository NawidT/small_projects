# PadBook candidate brief

You are building **PadBook**, a trailhead overnight pad reservation system. People overnight at a busy trailhead: tent pads, van pads, an RV pull-through, a group site.

AI tools are expected. Cursor, Copilot, Claude Code, ChatGPT, or anything else you already use is fine. You will be asked to explain every line you ship, including lines a model wrote.

**Time box:** 90 minutes of building in a live session, or 4 hours if this is a take-home. It is better to ship one correct loop than five half-wired endpoints.

**Stack constraints (do not change these):**

- Backend: Python 3.11+, FastAPI, stdlib `sqlite3` only (no ORM, no Redis, no extra database)
- Frontend: the HTML/CSS/JS already in `frontend/` — `fetch`, no React/Vue, no CSS framework
- Validation: Pydantic is already a FastAPI dependency; use it

---

## Product

PadBook has three seeded people:

| Email | Password | Role |
| --- | --- | --- |
| `drew@padbook.test` | `trailhead` | member |
| `ellis@padbook.test` | `trailhead` | member |
| `finn@padbook.test` | `trailhead` | staff (ranger) |

Log in, then work as those users. You do not need registration.

### Rules the system has to enforce

1. **Holds.** A member can hold a quantity of a pad type for **15 minutes**. A hold is a reservation, not a stay. If they do not claim it before `expires_at`, the hold is dead and must not consume inventory.
2. **Availability.** Pads remaining = `total_quantity` minus pads on **open stays** (not yet departed) minus pads on **unexpired holds**. A hold and a stay both make those pads unavailable to everyone else.
3. **Claim.** Claiming converts a hold you own into a stay, or (if you prefer) creates a stay directly when pads remain. Stay length is `stay_nights` on the pad. Quantity defaults to 1 if the client omits it.
4. **Depart.** The owner of a stay, or any staff user, can mark it departed. A second departure is a no-op success, not an error.
5. **Isolation.** A member may list and fetch **only their own** holds and stays. They must get `404` (not `403`) if they guess another member's id — do not advertise that the row exists. Staff may list all stays.
6. **No double-book.** If two members try to take the last pad of a type at the same time, exactly one request succeeds. The other gets `409`.
7. **History.** `GET /api/me/stays` returns current *and* past stays for the caller, newest first. The UI should let someone look at what they booked earlier.

The seed database already has a story in it. Read `backend/app/seed.py` before you trust the pad map numbers.

### Must-have (this is the bar)

A person can log in, see the pad map with honest availability, hold a pad, claim it, see it on **My itinerary**, depart, and **not** see another member's stays. Two concurrent claims of a last pad must not both succeed.

Login and `GET /api/pads` already exist so you have an anchor. Everything else in the API is stubbed with `501`.

### Stretch (only if the must-have loop works)

- Waitlist: when a pad type has zero remaining, a member can join a FIFO queue; a departure creates a fresh 15-minute hold for the person at the front
- Ranger page: Finn can see every open stay and force-depart
- `Idempotency-Key` header on `POST /api/stays` so a retried claim does not create two stays
- Clock freeze: honor `PADBOOK_NOW` (ISO-8601 UTC) so expiry can be tested without sleeping

Cutting stretch is expected. A working hold → claim → depart path beats an unfinished waitlist.

---

## API contract

Base URL: `http://127.0.0.1:8000/api`

All endpoints except `GET /health` and `POST /auth/login` require `Authorization: Bearer <token>`.

| Method | Path | Status in starter | Notes |
| --- | --- | --- | --- |
| `GET` | `/health` | done | `{ "ok": true }` |
| `POST` | `/auth/login` | done | `{ "email", "password" }` → `{ "token", "user" }` |
| `GET` | `/pads` | done | Pad map. `available` must follow the rules above. |
| `POST` | `/holds` | 501 | `{ "pad_id", "quantity?" }` → hold |
| `GET` | `/me/holds` | 501 | Caller's holds, including expired, newest first |
| `POST` | `/stays` | 501 | `{ "pad_id", "hold_id?", "quantity?" }` |
| `GET` | `/me/stays` | 501 | Caller's stays, including departed |
| `POST` | `/stays/{id}/depart` | 501 | Depart |
| `GET` | `/stays/{id}` | 501 | Single stay; isolation still applies |
| `GET` | `/staff/stays` | 501 | Staff only; `403` for members |
| `POST` | `/pads/{id}/waitlist` | 501 | Stretch |

JSON field names are snake_case. Timestamps are UTC ISO-8601 with a `Z` suffix.

Error shape: `{ "detail": "..." }` with the obvious status codes (`401`, `403`, `404`, `409`, `422`).

---

## How to run

From `starter/` (in this repo that is `test02/starter/`):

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

1. **Does the loop work?** Hold, claim, isolation, no double-book, expired holds release inventory.
2. **Did you catch bad helpers?** There is existing availability code in the repo. It may or may not match the product rules. Do not assume it is right because it is already here.
3. **How you used AI.** Take-home: fill in `AI_USAGE.md`. Live: we will ask what you delegated, what you rejected, and what you would change for production.
4. **Judgment under a time box.** Scope cuts are fine. Silent double-book, leaked stays, or a UI that cannot complete a claim are not.

Write conventions you want an agent to follow in `AGENTS.md` if that helps you. That file is part of the signal, not busywork.

---

## Submission

Live: leave the server running and walk us through the demo as Drew, then as Ellis.

Take-home: zip the `starter/` directory (including `padbook.db` is unnecessary; we re-seed). Keep `AI_USAGE.md`. Do not add dependencies that violate the stack constraints.
