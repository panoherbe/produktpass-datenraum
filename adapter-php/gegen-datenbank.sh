#!/usr/bin/env bash
# PHP-Adapter gegen die echte Bestandsdatenbank: MariaDB mit den Beispieldaten und dem nur lesenden Benutzer, daneben
# der Adapter (Image-Stufe laufzeit), dann tests/test_adapter_php.py in einem Python-Container im selben Netz.
# Keine Ports nach außen; räumt Container und Netz am Ende ab. Läuft in der CI und lokal (nur Docker nötig).
set -euo pipefail
cd "$(dirname "$0")/.."
N=adapter-probe
aufraeumen() {
  docker rm -f "$N-db" "$N-php" >/dev/null 2>&1 || true
  docker network rm "$N" >/dev/null 2>&1 || true
  docker image rm produktpass-datenraum/adapter-php:probe >/dev/null 2>&1 || true
}
trap aufraeumen EXIT
gesund() {  # gesund <container> <sekunden>
  for _ in $(seq 1 "$2"); do
    [ "$(docker inspect -f '{{.State.Health.Status}}' "$1")" = healthy ] && return 0
    sleep 1
  done
  docker logs --tail 30 "$1"; return 1
}
docker build -q --target laufzeit -t produktpass-datenraum/adapter-php:probe adapter-php >/dev/null
docker network create "$N" >/dev/null
docker run -d --name "$N-db" --network "$N" -e MARIADB_DATABASE=bestand -e MARIADB_USER=produktpass \
  -e MARIADB_PASSWORD=nur-lokal-im-testnetz -e MARIADB_RANDOM_ROOT_PASSWORD=1 \
  -v "$PWD/daten/bestand.sql:/docker-entrypoint-initdb.d/01-bestand.sql:ro" \
  -v "$PWD/daten/lesebenutzer.sql:/docker-entrypoint-initdb.d/02-lesebenutzer.sql:ro" \
  --health-cmd "healthcheck.sh --connect --innodb_initialized" --health-interval 2s mariadb:11.4 >/dev/null
gesund "$N-db" 120
docker run -d --name "$N-php" --network "$N" --read-only --tmpfs /tmp -e BESTAND_HOST="$N-db" \
  -e BESTAND_BENUTZER=adapter_lesen -e BESTAND_PASSWORT=nur-lokal-im-testnetz-lesen \
  produktpass-datenraum/adapter-php:probe >/dev/null
gesund "$N-php" 60
docker run --rm --network "$N" --user "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 \
  -v "$PWD":/repo:ro -w /repo \
  -e ADAPTER_URL="http://$N-php:8080" \
  -e BESTAND_DSN="mysql://produktpass:nur-lokal-im-testnetz@$N-db:3306/bestand" \
  -e LESE_DSN="mysql://adapter_lesen:nur-lokal-im-testnetz-lesen@$N-db:3306/bestand" \
  python:3.13-slim sh -c "pip install -q --user --no-warn-script-location --disable-pip-version-check $(grep -E '^(pymysql|pytest)==' requirements.txt | tr '\n' ' ') \
    && python -m pytest -q -p no:cacheprovider tests/test_adapter_php.py"
