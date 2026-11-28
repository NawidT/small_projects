# PadBook Interview Notes

## Nouns

Users hold or claim pads for overnight stays.

Pads are inventory types (tent, van, RV, …), not individual numbered spots.

Stay is a pad owned by someone until they depart (or until due).
Hold is a short reservation that can become a stay if claimed in time.

Users (id, name, email, role)

Pads (id, name, category, total_quantity, stay_nights)
- available is computed, not stored as source of truth:
  available = total_quantity − open stays − unexpired holds

Stays (id, user_id, pad_id, hold_id?, quantity, started_at, due_at, departed_at?)
- depart soft-sets departed_at; do not delete the row (history)

Holds (id, user_id, pad_id, quantity, created_at, expires_at)
- live hold only if expires_at > now
- expired means expires_at <= now (inclusive)

## SSSD

for a normal claim (POST /api/stays):
user creates a claim with pad_id, optional hold_id, quantity default 1
check available >= quantity asked, OR convert own hold whose quantity covers it
add a row to stays; if hold_id, mark/clear that hold as converted
once departed, set departed_at (keep row for history)

for a hold (POST /api/holds):
add a row onto the holds table with expires_at = now + 15 minutes
no background timer required — availability ignores holds where expires_at <= now

for a depart (POST /api/stays/{id}/depart):
set departed_at if not already set; second depart is no-op success
owner or staff may depart

## API

| Spec | Behavior |
| --- | --- |
| POST /api/holds | { pad_id, quantity? } → create hold (qty default 1) |
| GET /api/me/holds | caller's holds including expired, newest first |
| POST /api/stays | { pad_id, hold_id?, quantity? } → claim |
| GET /api/me/stays | caller's stays including departed, newest first |
| POST /api/stays/{id}/depart | depart; second depart no-op success |
| GET /api/stays/{id} | single stay; member isolation → 404 |
| GET /api/staff/stays | staff only; 403 for members |
| POST /api/pads/{id}/waitlist | stretch |

Already done: GET /health, POST /auth/login, GET /pads

## Defaults / rules locked in

- Quantity defaults to 1 if omitted
- Hold TTL: 15 minutes
- Expired hold: expires_at <= now
- Direct claim without a hold allowed if pads remain
- Member accessing another user's stay/hold → 404 (not 403)
- Last-pad race → one 200, others 409

## Key Points

- Read seed.py before trusting pad map numbers
- Verify existing availability helper against product rules before reusing
- Must-have: hold → claim → my stays → depart → isolation → no double-book
- Stretch: waitlist, ranger force-depart UI, Idempotency-Key, PADBOOK_NOW
