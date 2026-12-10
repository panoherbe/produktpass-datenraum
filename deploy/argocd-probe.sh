#!/usr/bin/env bash
# Ausrollen mit Argo CD auf Kubernetes (kind): Argo CD in festem Stand installieren (core-install, Prüfsumme), das
# Helm-Chart des Produktpass-Dienstes als Helm-Repository im Cluster bereitstellen, eine Argo-CD-Application anlegen
# (deploy/argocd/application.yaml) und warten, bis Argo CD sie als „Synced“ und „Healthy“ meldet; danach die Pässe
# abfragen. Erwartet: 4 freigegebene Pässe (der fünfte Artikel enthält einen eingespielten Fehler).
# Braucht docker, kind, kubectl, helm, curl. Läuft auch in der CI (.github/workflows/ci.yml).
#   deploy/argocd-probe.sh            ERGEBNIS=<datei> schreibt das Ergebnis zusätzlich als JSON
set -euo pipefail
cd "$(dirname "$0")/.."
ARGOCD_VERSION=v3.6.6
ARGOCD_SHA256=148cc5d3c84c8b6c3b12148f282bbf7e2e80798b6cc2f9d916268ecc01e5be6b
CLUSTER="${CLUSTER:-produktpass-argocd}"
IMAGE="produktpass-datenraum/dienst:lokal"
ARBEIT="$(mktemp -d)"
aufraeumen() { [ "${BEHALTEN:-0}" = 1 ] || kind delete cluster --name "$CLUSTER" >/dev/null 2>&1 || true; rm -rf "$ARBEIT"; }
trap aufraeumen EXIT

t0=$(date +%s)
kind create cluster --name "$CLUSTER" --wait 180s
[ "${OHNE_BAU:-0}" = 1 ] || docker build -q -t "$IMAGE" -f dienst/Dockerfile .
kind load docker-image "$IMAGE" --name "$CLUSTER"

# Argo CD (nur die Kernkomponenten, ohne Oberfläche und Anmeldung), Manifest mit Prüfsumme
curl -sfLo "$ARBEIT/argocd.yaml" \
  "https://raw.githubusercontent.com/argoproj/argo-cd/$ARGOCD_VERSION/manifests/core-install.yaml"
echo "$ARGOCD_SHA256  $ARBEIT/argocd.yaml" | sha256sum -c --quiet
kubectl create namespace argocd
kubectl apply -n argocd --server-side -f "$ARBEIT/argocd.yaml" >/dev/null
kubectl -n argocd rollout status deploy/argocd-repo-server --timeout=300s
kubectl -n argocd rollout status statefulset/argocd-application-controller --timeout=300s

# Bestandsdatenbank mit den Beispieldaten und Zugang für den Dienst (wie deploy/kind-probe.sh)
kubectl create configmap bestand-sql --from-file=01-bestand.sql=daten/bestand.sql
kubectl apply -f deploy/kind/bestand-db.yaml
kubectl create secret generic produktpass-bestand \
  --from-literal=dsn=mysql://produktpass:nur-lokal-im-testnetz@bestand-db:3306/bestand

# Helm-Repository im Cluster mit genau dem Chart dieses Stands
helm lint deploy/helm/produktpass-dienst
helm package -d "$ARBEIT/repo" deploy/helm/produktpass-dienst >/dev/null
helm repo index "$ARBEIT/repo" --url http://helm-repo.default.svc.cluster.local
kubectl create configmap helm-repo --from-file="$ARBEIT/repo"
kubectl apply -f deploy/argocd/helm-repo.yaml
kubectl rollout status deploy/helm-repo --timeout=180s
kubectl rollout status deploy/bestand-db --timeout=240s

# Ausrollen: nur die Application; den Rest macht Argo CD
t1=$(date +%s)
kubectl apply -f deploy/argocd/application.yaml
zustand=""
for _ in $(seq 1 150); do
  zustand=$(kubectl -n argocd get application produktpass \
    -o jsonpath='{.status.sync.status}/{.status.health.status}' 2>/dev/null || true)
  [ "$zustand" = "Synced/Healthy" ] && break
  sleep 2
done
dauer_sync=$(( $(date +%s) - t1 ))
echo "Argo CD $ARGOCD_VERSION: Application produktpass $zustand nach $dauer_sync s"
if [ "$zustand" != "Synced/Healthy" ]; then
  kubectl -n argocd get application produktpass -o yaml | sed -n '/^status:/,$p' | head -60
  kubectl get pods -A
  exit 1
fi
revision=$(kubectl -n argocd get application produktpass -o jsonpath='{.status.sync.revision}')
# je Ressource der Abgleich (Argo CD 3 speichert den Zustand einzelner Ressourcen nicht mehr in der Application)
ressourcen=$(kubectl -n argocd get application produktpass \
  -o jsonpath='{range .status.resources[*]}{.kind}/{.name}={.status} {end}' | sed 's/ $//')

kubectl port-forward svc/produktpass 18098:8000 >"$ARBEIT/port-forward.log" 2>&1 &
pf=$!
for _ in $(seq 1 30); do curl -sf localhost:18098/gesund >/dev/null && break; sleep 1; done
antwort=$(curl -sf localhost:18098/api/paesse) || { cat "$ARBEIT/port-forward.log"; exit 1; }
kill "$pf"
anzahl=$(printf '%s' "$antwort" | grep -o '"freigegeben":true' | wc -l | tr -d ' ')
echo "Argo CD: Revision $revision, Ressourcen: $ressourcen"
echo "Argo CD: freigegebene Pässe $anzahl, Dauer insgesamt $(( $(date +%s) - t0 )) s"
if [ -n "${ERGEBNIS:-}" ]; then
  printf '{"argocd": "%s", "application": "produktpass", "zustand": "%s", "chart_revision": "%s", "ressourcen": "%s", "freigegebene_paesse": %s, "sekunden_bis_synced_healthy": %s, "gemessen": "%s"}\n' \
    "$ARGOCD_VERSION" "$zustand" "$revision" "$ressourcen" "$anzahl" "$dauer_sync" "$(date -Iseconds)" > "$ERGEBNIS"
fi
test "$anzahl" = 4
