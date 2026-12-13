#!/usr/bin/env bash
set -euo pipefail

GENERATED="src/edgar_parser/filing_envelope_generated.py"
SCHEMA=".schema/filing-envelope.schema.json"

if [ ! -f "$SCHEMA" ]; then
  echo "$SCHEMA not found. Run 'make fetch-schema' first."
  exit 1
fi

TMP="$(mktemp --suffix=.py)"
trap 'rm -f "$TMP"' EXIT

# Same generator and options as 'make generate' (from pyproject.toml),
# writing to a temp file instead of over the committed one.
uv run --locked datamodel-codegen --output "$TMP"

if ! diff -u "$GENERATED" "$TMP"; then
  echo
  echo "$GENERATED doesn't match what generation currently produces."
  echo "If you hand-edited it, revert and run 'make generate' instead."
  echo "If the schema or generator changed, run 'make generate' and stage the result."
  exit 1
fi
