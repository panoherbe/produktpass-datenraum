#!/usr/bin/env bash
# Barrierefreiheit der Oberfläche prüfen (axe-core in Chromium, im offiziellen Playwright-Image).
#   tests/barrierefreiheit/pruefen.sh <basis-url> <ausgabe.json>
# Die Oberfläche muss laufen (datenraum/start.sh oder wie in der CI: Dienst mit Bestandsdatenbank).
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
BASIS="${1:-http://127.0.0.1:8099}"; AUSGABE="$(cd "$(dirname "${2:-barrierefreiheit.json}")" && pwd)/$(basename "${2:-barrierefreiheit.json}")"
PLAYWRIGHT=1.65.2; AXE=4.14.1
docker run --rm --network host --user "$(id -u):$(id -g)" -e HOME=/tmp -e npm_config_cache=/tmp/.npm \
  -v "$HIER":/pruefung:ro -v "$(dirname "$AUSGABE")":/ausgabe "mcr.microsoft.com/playwright:v$PLAYWRIGHT-noble" \
  bash -c "mkdir -p /tmp/axe && cd /tmp/axe && cp /pruefung/axe.mjs . && npm init -y >/dev/null &&
           npm install --no-save --no-audit --no-fund --silent playwright@$PLAYWRIGHT axe-core@$AXE &&
           node axe.mjs '$BASIS' '/ausgabe/$(basename "$AUSGABE")'"
