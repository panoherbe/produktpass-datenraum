#!/usr/bin/env bash
# Hängt die eigenen EDC-Erweiterungen in einen constructx-edc-Quellbaum ein, je als Unterprojekt und als Abhängigkeit
# der Control Plane (PostgreSQL, HashiCorp Vault). So entstehen sie gegen genau die EDC-Version dieses Stands
# (con-x-edcVersion in gradle.properties) und landen im selben Jar wie der Konnektor. Wiederholbar: hängt nichts
# doppelt ein.
#   edc-erweiterung/  :edc-extensions:produktpass-pruefstatus  „nur freigegebene Datenangebote“
#   edc-tck/          :edc-extensions:produktpass-tck          Vorbereitung für das Dataspace Protocol TCK (nur mit
#                                                              produktpass.tck.vorbereitung=true wirksam)
#   bau/erweiterung-einhaengen.sh <pfad zu constructx-edc>
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
EDC="${1:?Pfad zu constructx-edc}"
CP=edc-controlplane/edc-controlplane-construct-x/con-x-controlplane-postgresql-hashicorp-vault

einhaengen() {  # einhaengen <ordner im repo> <modul unter edc-extensions/>
  local modul="edc-extensions/$2" projekt
  projekt=":${modul//\//:}"
  rm -rf "${EDC:?}/$modul"
  mkdir -p "$EDC/$modul"
  cp -R "$HIER/../$1/." "$EDC/$modul/"
  grep -q "include(\"$projekt\")" "$EDC/settings.gradle.kts" ||
    printf '\n// produktpass-datenraum: bau/erweiterung-einhaengen.sh\ninclude("%s")\n' "$projekt" >> "$EDC/settings.gradle.kts"
  grep -q "project(\"$projekt\")" "$EDC/$CP/build.gradle.kts" ||
    printf '\n// produktpass-datenraum: bau/erweiterung-einhaengen.sh\ndependencies { implementation(project("%s")) }\n' \
      "$projekt" >> "$EDC/$CP/build.gradle.kts"
  echo "Erweiterung $projekt eingehängt (EDC $(grep '^con-x-edcVersion=' "$EDC/gradle.properties" | cut -d= -f2))"
}
einhaengen edc-erweiterung produktpass-pruefstatus
einhaengen edc-tck produktpass-tck
