#!/usr/bin/env bash
# Second-terminal client: hit the local FastAPI server checkout path.
set -euo pipefail
BASE="${NEXLOAN_BASE:-http://127.0.0.1:8000/api}"

echo "== health =="
curl -sS "$BASE/health"
echo

echo "== login as Blair =="
TOKEN=$(curl -sS -X POST "$BASE/auth/login" \
  -H 'Content-Type: application/json' \
  -d '{"email":"blair@nexloan.test","password":"neighborhood"}' \
  | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])')
echo "token acquired"

echo "== catalog =="
curl -sS "$BASE/items" -H "Authorization: Bearer $TOKEN" | python3 -m json.tool | head -n 40

echo "== checkout cordless drill (item_id=2) =="
curl -sS -X POST "$BASE/loans" \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"item_id":2}' | python3 -m json.tool

echo "== hold unavailable circular saw (item_id=1) expect 409 =="
curl -sS -o /tmp/nexloan_hold.json -w "HTTP %{http_code}\n" -X POST "$BASE/holds" \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"item_id":1}'
python3 -m json.tool </tmp/nexloan_hold.json
