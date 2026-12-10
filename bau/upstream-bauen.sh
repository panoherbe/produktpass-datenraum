#!/usr/bin/env bash
# Holt die Construct-X-Quellen in festen Ständen und baut daraus die drei Images des lokalen Testbeds:
# Konnektor (Control Plane, Data Plane) und Wallet; danach mit bau/zusatz-bauen.sh Katalog, Policy Hub und TCK.
# Die fertigen Images des Projekts liegen in einer geschlossenen Registry; die Quellen sind offen (Apache-2.0).
# Alles läuft in Containern, nichts auf dem Host.
# In die Control Plane kommt die eigene Erweiterung edc-erweiterung/ („nur freigegebene Datenangebote“): erst ihre
# JUnit-Tests, dann im selben Jar wie der Konnektor (bau/erweiterung-einhaengen.sh); ebenso die Vorbereitung für das
# Dataspace Protocol TCK (edc-tck/, nur für den Lauf des TCK eingeschaltet).
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=upstream.env
source "$HIER/upstream.env"
ZIEL="${UPSTREAM_DIR:-$HIER/../upstream}"
CACHE="${GRADLE_CACHE:-$HIER/../.gradle-cache}"
mkdir -p "$ZIEL" "$CACHE"
U=$(id -u); G=$(id -g)
CP=edc-controlplane/edc-controlplane-construct-x/con-x-controlplane-postgresql-hashicorp-vault
DP=edc-dataplane/edc-dataplane-construct-x/con-x-dataplane-postgresql-hashicorp-vault
W=launcher/con-x-wallet
git_in_container() { docker run --rm --user "$U:$G" -v "$ZIEL":/w -w /w alpine/git:2.47.2 "$@"; }

holen() {  # holen <repo> <commit>
  if [ ! -d "$ZIEL/$1/.git" ]; then git_in_container clone -q "https://github.com/project-construct-x/$1.git"; fi
  git_in_container -C "$1" fetch -q origin
  # die beiden Dateien, in die erweiterung-einhaengen.sh schreibt, vor dem Wechsel des Stands zurücksetzen
  if [ "$1" = constructx-edc ]; then git_in_container -C "$1" checkout -q -- settings.gradle.kts "$CP/build.gradle.kts"; fi
  git_in_container -C "$1" -c advice.detachedHead=false checkout -q "$2"
  # Submodule (die Wallet holt so ihre Superuser-Erweiterung von Fraunhofer ISST)
  if [ -f "$ZIEL/$1/.gitmodules" ] && [ "$1" = wallet ]; then
    rm -rf "$ZIEL/$1/extensions/super-user-seed-extension/build"
    git_in_container -C "$1" submodule update -q --init --recursive
  fi
  echo "$1 $(git_in_container -C "$1" log -1 --format='%h %cs %s')"
}
holen constructx-edc "$CONSTRUCTX_EDC_COMMIT"
holen wallet "$WALLET_COMMIT"
holen script-collection "$SCRIPT_COLLECTION_COMMIT"
holen constructx-ontologies "$ONTOLOGIES_COMMIT"
"$HIER/erweiterung-einhaengen.sh" "$ZIEL/constructx-edc"

# Gaia-X-Ontologie mit SHACL-Formen in fester Version, Prüfsumme geprüft
mkdir -p "$ZIEL/gaia-x-ontology"
GX_TGZ="gaia-x-ontology-$GAIAX_ONTOLOGIE_VERSION.tgz"
if [ ! -f "$ZIEL/gaia-x-ontology/$GX_TGZ" ]; then
  docker run --rm --user "$U:$G" -e HOME=/tmp -v "$ZIEL/gaia-x-ontology":/w -w /w node:22-alpine \
    npm pack -q "@gaia-x/ontology@$GAIAX_ONTOLOGIE_VERSION" >/dev/null
fi
echo "$GAIAX_ONTOLOGIE_SHA256  $ZIEL/gaia-x-ontology/$GX_TGZ" | sha256sum -c --quiet
tar xzf "$ZIEL/gaia-x-ontology/$GX_TGZ" -C "$ZIEL/gaia-x-ontology"
echo "gaia-x-ontology $GAIAX_ONTOLOGIE_VERSION"

gradle() {  # gradle <repo> <tasks und Optionen...>
  docker run --rm --user "$U:$G" -e HOME=/tmp -e GRADLE_USER_HOME=/cache -v "$CACHE":/cache \
    -v "$ZIEL/$1":/src -w /src eclipse-temurin:25-jdk ./gradlew --no-daemon -q "${@:2}"
}
in_jar() {  # in_jar <jar> <klasse>: steckt die Klasse im Jar?
  docker run --rm -v "$(dirname "$1")":/j:ro eclipse-temurin:25-jdk jar tf "/j/$(basename "$1")" | grep -c "$2"
}
# Eigene Erweiterung: zuerst ihre JUnit-Tests (bricht bei einem Fehler ab), dann mit dem Konnektor in ein Jar
gradle constructx-edc :edc-extensions:produktpass-pruefstatus:test --rerun
grep -ho 'tests="[0-9]*" skipped="[0-9]*" failures="[0-9]*" errors="[0-9]*"' \
  "$ZIEL/constructx-edc/edc-extensions/produktpass-pruefstatus/build/test-results/test/"*.xml | sed 's/^/JUnit Erweiterung: /'
gradle constructx-edc ":${CP//\//:}:shadowJar" ":${DP//\//:}:shadowJar" -x test -x javadoc
CPJAR="$ZIEL/constructx-edc/$CP/build/libs/$(basename "$CP").jar"
[ "$(in_jar "$CPJAR" 'com/panoherbe/produktpass/edc/PruefstatusExtension.class')" = 1 ] ||
  { echo "Erweiterung fehlt im Jar der Control Plane" >&2; exit 1; }
echo "Erweiterung im Jar der Control Plane: ja"
[ "$(in_jar "$CPJAR" 'com/panoherbe/produktpass/edc/tck/setup/TckSetupExtension.class')" = 1 ] ||
  { echo "TCK-Vorbereitung fehlt im Jar der Control Plane" >&2; exit 1; }
echo "TCK-Vorbereitung im Jar der Control Plane: ja (nur mit PRODUKTPASS_TCK_VORBEREITUNG=true wirksam)"
gradle wallet ":${W//\//:}:shadowJar" ":${W//\//:}:generateRuntimeClasspathDeps" -x test -x javadoc

for p in "$CP" "$DP"; do
  n=$(basename "$p"); d="$ZIEL/constructx-edc/$p"
  docker build -q -f "$d/build/resources/docker/Dockerfile" --build-arg JAR="build/libs/$n.jar" \
    --build-arg OTEL_JAR=build/resources/otel/opentelemetry-javaagent.jar --build-arg "ADDITIONAL_FILES=build/legal/*" \
    -t "produktpass-datenraum/$n:$CONSTRUCTX_EDC_COMMIT" "$d"
done
WD="$ZIEL/wallet/$W"; mkdir -p "$WD/build/docker"; cp "$ZIEL/wallet/LICENSE" "$WD/build/docker/"
J=$(find "$WD/build/libs" -maxdepth 1 -name '*.jar' -printf '%f\n' | head -1)
docker build -q --build-arg "JAR_FILE=$J" --build-arg VERSION_TAG="$WALLET_COMMIT" --build-arg IMAGE_CREATED="$(date -Is)" \
  -t "produktpass-datenraum/con-x-wallet:$WALLET_COMMIT" "$WD"

# Katalog (registry), Policy Hub und Dataspace Protocol TCK
"$HIER/zusatz-bauen.sh"
docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep '^produktpass-datenraum/'
