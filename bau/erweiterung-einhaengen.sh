#!/usr/bin/env bash
# Hängt die eigene EDC-Erweiterung (edc-erweiterung/, „nur freigegebene Datenangebote“) in einen constructx-edc-
# Quellbaum ein: als Unterprojekt :edc-extensions:produktpass-pruefstatus und als Abhängigkeit der Control Plane
# (PostgreSQL, HashiCorp Vault). So entsteht sie gegen genau die EDC-Version dieses Stands (con-x-edcVersion in
# gradle.properties) und landet im selben Jar wie der Konnektor. Wiederholbar: hängt nichts doppelt ein.
#   bau/erweiterung-einhaengen.sh <pfad zu constructx-edc>
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
EDC="${1:?Pfad zu constructx-edc}"
MODUL=edc-extensions/produktpass-pruefstatus
PROJEKT=":${MODUL//\//:}"
CP=edc-controlplane/edc-controlplane-construct-x/con-x-controlplane-postgresql-hashicorp-vault

rm -rf "${EDC:?}/$MODUL"
mkdir -p "$EDC/$MODUL"
cp -R "$HIER/../edc-erweiterung/." "$EDC/$MODUL/"
grep -q "include(\"$PROJEKT\")" "$EDC/settings.gradle.kts" ||
  printf '\n// produktpass-datenraum: bau/erweiterung-einhaengen.sh\ninclude("%s")\n' "$PROJEKT" >> "$EDC/settings.gradle.kts"
grep -q "project(\"$PROJEKT\")" "$EDC/$CP/build.gradle.kts" ||
  printf '\n// produktpass-datenraum: bau/erweiterung-einhaengen.sh\ndependencies { implementation(project("%s")) }\n' \
    "$PROJEKT" >> "$EDC/$CP/build.gradle.kts"
echo "Erweiterung $PROJEKT eingehängt (EDC $(grep '^con-x-edcVersion=' "$EDC/gradle.properties" | cut -d= -f2))"
