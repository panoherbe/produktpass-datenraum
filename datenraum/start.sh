#!/usr/bin/env bash
# Startet den Datenraum: Construct-X-Testbed (zwei Konnektoren, drei Wallets, Vault, Postgres) plus
# Bestandsdatenbank und Produktpass-Dienst. Danach führt `datenraum/start.sh ablauf` den ganzen Ablauf aus.
#   datenraum/start.sh            Dienste starten (wartet, bis alle gesund sind)
#   datenraum/start.sh ablauf     Ablauf ausführen, Ergebnis nach nachweis/<Datum>/
#   datenraum/start.sh stopp      alles beenden und Daten löschen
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
  start)  dc up -d --build --wait ;;
  ablauf) dc --profile ablauf run --rm ablauf ;;
  stopp)  dc --profile ablauf down -v --remove-orphans ;;
  *)      dc "$@" ;;
esac
