#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/dist"
mkdir -p "$OUT"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

cp -R "$ROOT/starter/." "$STAGE/padbook/"
cp "$ROOT/CANDIDATE.md" "$STAGE/padbook/CANDIDATE.md"
rm -rf "$STAGE/padbook/.venv" "$STAGE/padbook/.pytest_cache"
find "$STAGE" -name '__pycache__' -type d -exec rm -rf {} +
find "$STAGE" -name 'padbook.db*' -delete

ZIP="$OUT/padbook-candidate.zip"
rm -f "$ZIP"
(cd "$STAGE" && zip -r "$ZIP" padbook >/dev/null)
echo "wrote $ZIP"
