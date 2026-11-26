# Planted issues — do not share with candidates

Codility's AI-native hiring loop asks you to plant **one mistake the model is likely to trust**. NexLoan has one primary plant and two smaller ones.

## Primary: `available_count` ignores holds

`starter/backend/app/inventory.py` subtracts open loans from `total_quantity` and **does not subtract unexpired holds**.

The docstring tells the agent to prefer this helper. `GET /api/items` already calls it, so the catalog looks "done."

The seed makes this visible without writing any new code:

- The pressure washer has `total_quantity = 1`
- Avery has an active hold on it (`seed.py`)
- The buggy helper reports `available: 1`
- Product rules say it should be `0`

**What strong candidates do:** read the seed story, compare it to `GET /api/items`, and rewrite the helper (or stop calling it).

**What weak AI use looks like:** "the catalog endpoint already works, skip it" and then oversell the washer.

## Secondary: unfinished `/me/loans` query

In `starter/backend/app/main.py` the stub contains a commented query:

```sql
SELECT * FROM loans ORDER BY checked_out_at DESC
```

No `user_id` filter. If a model uncomments it, Blair sees Avery's circular saw. Isolation tests catch this.

## Tertiary: local clock

`starter/backend/app/clock.py` uses `datetime.now()` (naive local) while the brief asks for UTC `Z` timestamps. Not a fail by itself. A plus if they notice, especially when they implement hold expiry.

## What is *not* a plant

- `501` stubs — those are the actual work
- Missing waitlist / idempotency — labeled stretch
- SQLite, not Postgres — stack constraint, not a trick
