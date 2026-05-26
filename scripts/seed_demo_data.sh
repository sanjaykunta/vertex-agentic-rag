#!/usr/bin/env bash
set -euo pipefail

: "${BASE_URL:=http://localhost:8080}"

curl -sS -X POST "${BASE_URL}/documents" \
  -H "Content-Type: application/json" \
  -d @docs/sample_document.json | jq .

curl -sS -X POST "${BASE_URL}/ask" \
  -H "Content-Type: application/json" \
  -d '{"question":"How does the assistant handle private documents and evaluation?"}' | jq .
