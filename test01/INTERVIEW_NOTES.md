# NexLoan Interview Notes

## Nouns

Users have names and items they loan or hold
Items can be loaned

Loan is an item owned by someone for a date
Hold is an item that could be loaned if someone checks it out

Users (id, name, email, role)

Items (id, name, total_quantity, loan_days)
- available is computed, not stored as source of truth:
  available = total_quantity − unreturned loans − unexpired holds

Loans (id, user_id, item_id, hold_id?, quantity, checked_out_at, due_at, returned_at?)
- return soft-sets returned_at; do not delete the row (history)

Holds (id, user_id, item_id, quantity, created_at, expires_at)
- live hold only if expires_at > now
- expired means expires_at <= now (inclusive)


## SSSD

for a normal checkout (POST /api/loans):
user creates a checkout with item_id, optional hold_id, quantity default 1
check available >= quantity asked, OR convert own hold whose quantity covers it
add a row to Loans; if hold_id, mark/clear that hold as converted
once returned, set returned_at (keep row for history)

for a hold (POST /api/holds):
add a row onto the Holds table with expires_at = now + 10 minutes
no background timer required — availability ignores holds where expires_at <= now
at hold remove events (checkout conversion, or logical expiry on read)

for a return (POST /api/loans/{id}/return):
set returned_at if not already set; second return is no-op success
owner or staff may return

## API

Map to the given contract (not custom paths):

| Spec | Behavior |
| --- | --- |
| POST /api/holds | { item_id, quantity? } → create hold (qty default 1) |
| GET /api/me/holds | caller's holds including expired, newest first |
| POST /api/loans | { item_id, hold_id?, quantity? } → checkout |
| GET /api/me/loans | caller's loans including returned, newest first |
| POST /api/loans/{id}/return | return; second return no-op success |
| GET /api/loans/{id} | single loan; member isolation → 404 |
| GET /api/staff/loans | staff only; 403 for members |
| POST /api/items/{id}/waitlist | stretch |

Already done: GET /health, POST /auth/login, GET /items

Internal helper (not an HTTP route):
can_checkout / available_count — validate from Loans + Holds + Items

## Defaults / rules locked in

- Quantity defaults to 1 if omitted
- Expired hold: expires_at <= now
- Direct checkout without a hold allowed if copies remain
- Member accessing another user's loan/hold → 404 (not 403)
- Last-copy race → one 200, others 409
- Adjacent holds: two qty-1 holds on a 3-copy item leave 1 available
- No notification requirement for near-expiry holds or overdue loans

## Key Points

- Read seed.py before trusting catalog numbers (seed has existing loans/holds/history)
- Verify existing inventory helper against product rules before reusing
- Must-have: hold → checkout → my loans → return → isolation → no oversell
- Stretch (cut if needed): waitlist, staff force-return UI, Idempotency-Key, NEXLOAN_NOW

## Follow-Up Questions

- Availability: compute from open loans + unexpired holds vs mutate availablecount on Items?

## Action Items

- Align implementation to API contract above
- Soft-return loans; compute hold expiry at read time

## Implementation status (vs notes)

### Built now
- GET /api/health
- POST /api/auth/login
- GET /api/items
- POST /api/holds
- GET /api/me/holds
- POST /api/loans (checkout; optional hold_id)
- GET /api/me/loans
- GET /api/loans/{id}
- POST /api/loans/{id}/return
- GET /api/staff/loans

### Missing / not yet implemented (notes specify these)
- POST /api/items/{id}/waitlist — stretch; still returns 501
- Idempotency-Key on POST /api/loans — stretch; not wired
- Staff force-return UI polish — stretch (API return already works for staff)
- Background hold timer / /remove-hold — intentionally dropped; expiry is computed via expires_at

## Additional Notes

Live checkout verification: `starter/scripts/verify_checkout.sh` (second terminal curl client).
Integration tests: `starter/tests/test_checkout_integration.py` (real uvicorn + HTTP).
