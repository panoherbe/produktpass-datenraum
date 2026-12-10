#!/usr/bin/env bash
# Startet den Datenraum: Construct-X-Testbed (zwei Konnektoren, drei Wallets, Vault, Postgres) plus
# Bestandsdatenbank, PHP-Adapter und Produktpass-Dienst. Danach führt `datenraum/start.sh ablauf` den Ablauf aus.
#   datenraum/start.sh            Dienste bauen und starten (wartet, bis alle gesund sind); misst den Start
#                                 (ohne Bau) und schreibt ihn nach nachweis/<Datum>/start.json
#   datenraum/start.sh ablauf     Ablauf ausführen und die Gaia-X-Selbstbeschreibung prüfen, Ergebnis nach
#                                 nachweis/<Datum>/
#   datenraum/start.sh tck        Dataspace Protocol TCK gegen den Konnektor des Herstellers (dafür kurz mit der
#                                 TCK-Vorbereitung aus edc-tck/), Ergebnis nach nachweis/<Datum>/dsp-tck.json
#   datenraum/start.sh wallettausch  ssi-dim-wallet-stub als Wallet des Elektrobetriebs (nach dem Ablauf), Ergebnis
#                                 nachweis/<Datum>/wallet-tausch.json
#   datenraum/start.sh stopp      alles beenden und Daten löschen
# Ein anderer Ergebnisordner: NACHWEIS_DIR=… für Start und Ablauf gleich setzen.
set -euo pipefail
export REPO_DIR; REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
source "$REPO_DIR/bau/upstream.env"
export UPSTREAM_DIR="${UPSTREAM_DIR:-$REPO_DIR/upstream}" CONSTRUCTX_EDC_COMMIT WALLET_COMMIT REGISTRY_COMMIT POLICY_HUB_COMMIT WALLET_STUB_COMMIT
export HOST_UID HOST_GID; HOST_UID="$(id -u)"; HOST_GID="$(id -g)"
export NACHWEIS_DIR="${NACHWEIS_DIR:-$REPO_DIR/nachweis/$(date +%F)}"
mkdir -p "$NACHWEIS_DIR"
dc() { docker compose -f "$UPSTREAM_DIR/script-collection/docker/local-testbed/docker-compose.yaml" \
  -f "$REPO_DIR/datenraum/compose.yaml" "$@"; }

# Nach außen darf nur die Oberfläche offen sein, und nur auf 127.0.0.1 (prüft die zusammengeführte Konfiguration)
ports_pruefen() {
  dc --profile ablauf config --format json | python3 -c '
import json, sys
offen = [(n, p.get("host_ip", "0.0.0.0"), p.get("published")) for n, s in json.load(sys.stdin)["services"].items()
         for p in s.get("ports", [])]
falsch = [o for o in offen if o != ("produktpass-dienst", "127.0.0.1", "8099")]
print("Ports nach außen:", offen)
sys.exit(1 if falsch else 0)' || { echo "Abbruch: Ports nach außen offen" >&2; exit 1; }
}

case "${1:-start}" in
  start)
    ports_pruefen
    dc build -q
    t0=$(date +%s.%N)
    dc up -d --wait
    t1=$(date +%s.%N)
    printf '{"start_sekunden": %s, "container": %s, "gemessen": "%s"}\n' "$(awk -v a="$t0" -v b="$t1" \
      'BEGIN { printf "%.1f", b - a }')" "$(dc ps -q | wc -l)" "$(date -Iseconds)" > "$NACHWEIS_DIR/start.json"
    cat "$NACHWEIS_DIR/start.json" ;;
  ablauf)
    dc --profile ablauf run --rm ablauf || ergebnis=$?
    # Was der Katalog bei der DCP-Anmeldung, beim Registrieren und bei der Suche geprüft hat (Zeilen aus seinem Log,
    # ohne Token): SI-Token, Abfrage des Nachweises, erkanntes Format, Signaturen, abgelegte Tripel, Prüfprotokoll
    dc logs --no-color --no-log-prefix katalog 2>/dev/null |
      grep -E "accepted SI token|queryPresentations;|compat: DCP|match; Loire typ|verified kid|non-credential RDF|dcp_operation" |
      sed -E 's/^([^ ]+) +[A-Z]+ +[0-9]+ --- \[[^]]*\] \[[^]]*\] \[[^]]*\] /\1 /' > "$NACHWEIS_DIR/katalog-log.txt" || true
    [ -z "${ergebnis:-}" ] || exit "$ergebnis"
    dc --profile ablauf run --rm -v "$UPSTREAM_DIR/gaia-x-ontology/package":/gaia-x:ro ablauf \
      python -m wandler.gaiax --gaiax /gaia-x --ausgabe /nachweis ;;
  tck)    # Dataspace Protocol TCK gegen den Konnektor des Herstellers (nach dem Ablauf), Ergebnis dsp-tck.json
    T="$UPSTREAM_DIR/tck-lauf"; rm -rf "$T"; mkdir -p "$T"   # Arbeitsordner außerhalb des Repos (Token)
    # Control Plane des Herstellers für den Lauf mit eingeschalteter TCK-Vorbereitung (edc-tck/) neu starten, danach
    # wieder ohne; Daten bleiben in der Datenbank.
    PRODUKTPASS_TCK=true dc up -d --wait --no-deps provider-controlplane
    trap 'dc up -d --wait --no-deps provider-controlplane' EXIT
    dc --profile ablauf run --rm -v "$T":/tck ablauf python -m datenraum.tck vorbereiten --ordner /tck
    # Der Konnektor nennt in seinen DSP-Antworten zusätzlich den JSON-LD-Kontext https://w3id.org/edc/dspace/v0.0.1;
    # das TCK kennt nur die DSP-Kontexte. Das Dokument liegt im Konnektor, das TCK bekommt es von dort.
    docker run --rm --entrypoint unzip "produktpass-datenraum/con-x-controlplane-postgresql-hashicorp-vault:$CONSTRUCTX_EDC_COMMIT" \
      -p /app/edc-runtime.jar document/dspace-edc-context-v1.jsonld > "$T/edc-dspace.jsonld"
    docker run --rm --name tck --network con-x-test-network -v "$T":/tck \
      -v "$UPSTREAM_DIR/dsp-tck/dsp/dsp-tck/build/libs/dsp-tck-runtime.jar":/opt/dsp-tck-runtime.jar:ro \
      eclipse-temurin:17-jre java -Ddataspacetck.dsp.jsonld.context.edc.uri=https://w3id.org/edc/dspace/v0.0.1 \
      -Ddataspacetck.dsp.jsonld.context.edc.path=/tck/edc-dspace.jsonld \
      -jar /opt/dsp-tck-runtime.jar -config /tck/tck.properties > "$T/tck.log" 2>&1 || true
    rm -f "$T/tck.properties"
    dc logs --no-color provider-controlplane > "$T/provider-controlplane.log" 2>&1 || true   # zur Fehlersuche, nicht im Repo
    dc --profile ablauf run --rm -v "$T":/tck ablauf python -m datenraum.tck auswerten --ordner /tck --ausgabe /nachweis ;;
  wallettausch)   # ssi-dim-wallet-stub als Wallet des Elektrobetriebs: jeder Schritt mit Antwort, wallet-tausch.json
    dc --profile wallettausch up -d --wait stub-wallet
    dc --profile ablauf run --rm --no-deps ablauf python -m datenraum.wallettausch --ausgabe /nachweis
    dc --profile wallettausch rm -sf stub-wallet ;;
  stopp)  dc --profile ablauf --profile wallettausch down -v --remove-orphans ;;
  *)      dc "$@" ;;
esac
