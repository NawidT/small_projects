#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/dist"
mkdir -p "$OUT"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

cp -R "$ROOT/starter/." "$STAGE/nexloan/"
cp "$ROOT/CANDIDATE.md" "$STAGE/nexloan/CANDIDATE.md"
rm -rf "$STAGE/nexloan/.venv" "$STAGE/nexloan/.pytest_cache"
find "$STAGE" -name '__pycache__' -type d -exec rm -rf {} +
find "$STAGE" -name 'nexloan.db*' -delete

ZIP="$OUT/nexloan-candidate.zip"
rm -f "$ZIP"
(cd "$STAGE" && zip -r "$ZIP" nexloan >/dev/null)
echo "wrote $ZIP"
