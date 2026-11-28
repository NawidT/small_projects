# PadBook agent notes

This file is for you and whatever coding agent you use. Update it as you go. Interviewers read it.

## Constraints

- FastAPI + stdlib sqlite3 only. No ORM, no extra services.
- Do not replace the frontend stack. Use `fetch`.
- API lives under `/api`. Static files are served from `/`.
- Product rules are in README.md. Seed story is in `backend/app/seed.py`.

## What is already wired

- `POST /api/auth/login` and session tokens in the `sessions` table
- `GET /api/pads` (availability is computed — verify it against the rules)
- Frontend login + pad map fetch

## What is stubbed

Holds, stays, departures, me/staff list endpoints. They return 501.

## Conventions

- Parameterized SQL only
- UTC timestamps stored as ISO-8601 strings
- Member isolation: 404 on another user's stay/hold, never 403
- Commit inventory changes in a single SQLite transaction (`BEGIN IMMEDIATE`)
