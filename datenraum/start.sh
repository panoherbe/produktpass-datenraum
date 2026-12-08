#!/usr/bin/env bash
# Startet den Datenraum: Construct-X-Testbed (zwei Konnektoren, drei Wallets, Vault, Postgres) plus
# Bestandsdatenbank, PHP-Adapter und Produktpass-Dienst. Danach führt `datenraum/start.sh ablauf` den Ablauf aus.
#   datenraum/start.sh            Dienste bauen und starten (wartet, bis alle gesund sind); misst den Start
#                                 (ohne Bau) und schreibt ihn nach nachweis/<Datum>/start.json
#   datenraum/start.sh ablauf     Ablauf ausführen und die Gaia-X-Selbstbeschreibung prüfen, Ergebnis nach
#                                 nachweis/<Datum>/
#   datenraum/start.sh stopp      alles beenden und Daten löschen
# Ein anderer Ergebnisordner: NACHWEIS_DIR=… für Start und Ablauf gleich setzen.
set -euo pipefail
export REPO_DIR; REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
source "$REPO_DIR/bau/upstream.env"
export UPSTREAM_DIR="${UPSTREAM_DIR:-$REPO_DIR/upstream}" CONSTRUCTX_EDC_COMMIT WALLET_COMMIT
export HOST_UID HOST_GID; HOST_UID="$(id -u)"; HOST_GID="$(id -g)"
export NACHWEIS_DIR="${NACHWEIS_DIR:-$REPO_DIR/nachweis/$(date +%F)}"
mkdir -p "$NACHWEIS_DIR"
dc() { docker compose -f "$UPSTREAM_DIR/script-collection/docker/local-testbed/docker-compose.yaml" \
  -f "$REPO_DIR/datenraum/compose.yaml" "$@"; }

case "${1:-start}" in
  start)
    dc build -q
    t0=$(date +%s.%N)
    dc up -d --wait
    t1=$(date +%s.%N)
    printf '{"start_sekunden": %s, "container": %s, "gemessen": "%s"}\n' "$(awk -v a="$t0" -v b="$t1" \
      'BEGIN { printf "%.1f", b - a }')" "$(dc ps -q | wc -l)" "$(date -Iseconds)" > "$NACHWEIS_DIR/start.json"
    cat "$NACHWEIS_DIR/start.json" ;;
  ablauf)
    dc --profile ablauf run --rm ablauf
    dc --profile ablauf run --rm -v "$UPSTREAM_DIR/gaia-x-ontology/package":/gaia-x:ro ablauf \
      python -m wandler.gaiax --gaiax /gaia-x --ausgabe /nachweis ;;
  stopp)  dc --profile ablauf down -v --remove-orphans ;;
  *)      dc "$@" ;;
esac
