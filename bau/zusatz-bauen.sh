#!/usr/bin/env bash
# Baut die weiteren Construct-X-Bausteine aus den öffentlichen Quellen in festen Ständen (bau/upstream.env):
#   * Katalog: Construct-X registry (Federated Catalogue von Eclipse XFSC) mit Graphspeicher Fuseki; dazu ein kleiner
#     Patch (bau/katalog-testbed.patch), damit Katalog und Construct-X-Wallet im lokalen Testbed miteinander DCP
#     sprechen. Jede Änderung ist dort hinter einem Schalter (-Dfc.compat.*), ohne Schalter verhält sich der Katalog
#     wie im Original.
#   * Policy Hub (Construct-X): Backend (Spring Boot, PostgreSQL).
#   * Dataspace Protocol TCK (Eclipse Dataspace TCK): ausführbares Jar.
#   * ssi-dim-wallet-stub (Construct-X-Fork): Wallet für den Versuch, die Wallet einer Seite zu tauschen.
# Alles läuft in Containern; Aufruf durch bau/upstream-bauen.sh oder einzeln.
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=upstream.env
source "$HIER/upstream.env"
ZIEL="${UPSTREAM_DIR:-$HIER/../upstream}"
CACHE="${GRADLE_CACHE:-$HIER/../.gradle-cache}"
M2="${M2_CACHE:-$HIER/../.m2-cache}"
mkdir -p "$ZIEL" "$CACHE" "$M2"
U=$(id -u); G=$(id -g)
git_in_container() { docker run --rm --user "$U:$G" -v "$ZIEL":/w -w /w alpine/git:2.47.2 "$@"; }

holen() {  # holen <ordner> <url> <commit>
  if [ ! -d "$ZIEL/$1/.git" ]; then git_in_container clone -q "$2" "$1"; fi
  git_in_container -C "$1" fetch -q origin
  git_in_container -C "$1" reset -q --hard
  git_in_container -C "$1" -c advice.detachedHead=false checkout -q "$3"
  echo "$1 $(git_in_container -C "$1" log -1 --format='%h %cs %s')"
}
holen registry https://github.com/project-construct-x/registry.git "$REGISTRY_COMMIT"
holen policy-hub https://github.com/project-construct-x/policy-hub.git "$POLICY_HUB_COMMIT"
holen dsp-tck https://github.com/eclipse-dataspacetck/dsp-tck.git "$DSP_TCK_COMMIT"
holen ssi-dim-wallet-stub https://github.com/project-construct-x/ssi-dim-wallet-stub.git "$WALLET_STUB_COMMIT"

# Katalog: Patch einspielen, mit Maven bauen (Abhängigkeiten im Cache), Laufzeit-Image wie im Original-Dockerfile
cp "$HIER/katalog-testbed.patch" "$ZIEL/registry/.katalog-testbed.patch"
git_in_container -C registry apply .katalog-testbed.patch
rm -f "$ZIEL/registry/.katalog-testbed.patch"
echo "Katalog: Patch eingespielt ($(grep -c '^+++ ' "$HIER/katalog-testbed.patch") Dateien)"
docker run --rm --user "$U:$G" -e HOME=/tmp -e MAVEN_CONFIG=/tmp/.m2 -v "$M2":/m2 -v "$ZIEL/registry":/src -w /src \
  maven:3.9.16-eclipse-temurin-25 mvn -q -B -Dmaven.repo.local=/m2 install -DskipTests -Dcheckstyle.skip \
  -pl fc-service-server -am
docker build -q -f "$HIER/katalog.Dockerfile" -t "produktpass-datenraum/katalog:$REGISTRY_COMMIT" "$ZIEL/registry"
docker build -q -t "produktpass-datenraum/katalog-graph:$REGISTRY_COMMIT" "$ZIEL/registry/docker/fuseki"

# Policy Hub: Backend mit dem Dockerfile des Projekts
docker build -q -t "produktpass-datenraum/policy-hub:$POLICY_HUB_COMMIT" "$ZIEL/policy-hub/backend"

# Dataspace Protocol TCK: Jar (das Projekt verlangt JDK 17)
docker run --rm --user "$U:$G" -e HOME=/tmp -e GRADLE_USER_HOME=/cache -v "$CACHE":/cache -v "$ZIEL/dsp-tck":/src \
  -w /src eclipse-temurin:17-jdk ./gradlew --no-daemon -q :dsp:dsp-tck:shadowJar
ls -1 "$ZIEL/dsp-tck/dsp/dsp-tck/build/libs/"*.jar

# ssi-dim-wallet-stub: mit dem Dockerfile des Projekts für die Laufzeit ohne Datenbank
docker build -q -f "$ZIEL/ssi-dim-wallet-stub/runtimes/ssi-dim-wallet-stub-memory/src/main/docker/Dockerfile" \
  -t "produktpass-datenraum/wallet-stub:$WALLET_STUB_COMMIT" "$ZIEL/ssi-dim-wallet-stub"
docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep -E '^produktpass-datenraum/(katalog|policy-hub|wallet-stub)'
