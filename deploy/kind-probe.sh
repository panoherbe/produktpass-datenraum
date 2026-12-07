#!/usr/bin/env bash
# Probelauf auf Kubernetes (kind): Bestandsdatenbank, Helm-Chart des Produktpass-Dienstes, dann Abfrage der Pässe.
# Erwartet: 4 freigegebene Pässe (der fünfte Artikel enthält einen eingespielten Fehler und bleibt gesperrt).
# Braucht docker, kind, kubectl, helm, curl. Läuft auch in der CI (.github/workflows/ci.yml).
set -euo pipefail
cd "$(dirname "$0")/.."
CLUSTER="${CLUSTER:-produktpass}"
IMAGE="produktpass-datenraum/dienst:lokal"
aufraeumen() { [ "${BEHALTEN:-0}" = 1 ] || kind delete cluster --name "$CLUSTER" >/dev/null 2>&1 || true; }
trap aufraeumen EXIT

t0=$(date +%s)
kind create cluster --name "$CLUSTER" --wait 180s
[ "${OHNE_BAU:-0}" = 1 ] || docker build -q -t "$IMAGE" -f dienst/Dockerfile .
kind load docker-image "$IMAGE" --name "$CLUSTER"
kubectl create configmap bestand-sql --from-file=01-bestand.sql=daten/bestand.sql
kubectl apply -f deploy/kind/bestand-db.yaml
kubectl rollout status deploy/bestand-db --timeout=240s
kubectl create secret generic produktpass-bestand \
  --from-literal=dsn=mysql://produktpass:nur-lokal-im-testnetz@bestand-db:3306/bestand
helm lint deploy/helm/produktpass-dienst
helm install produktpass deploy/helm/produktpass-dienst --set networkPolicy.enabled=false --wait --timeout 180s \
  || { kubectl get pods; kubectl exec deploy/produktpass -- python -c "import urllib.request as u
try: print(u.urlopen('http://127.0.0.1:8000/gesund').read())
except Exception as e: print(e.read())"; exit 1; }
kubectl port-forward svc/produktpass 18099:8000 >/tmp/port-forward.log 2>&1 &
pf=$!
for _ in $(seq 1 30); do curl -sf localhost:18099/gesund >/dev/null && break; sleep 1; done
antwort=$(curl -sf localhost:18099/api/paesse) || { cat /tmp/port-forward.log; kubectl logs deploy/produktpass --tail 30; exit 1; }
kill "$pf"
anzahl=$(printf '%s' "$antwort" | grep -o '"freigegeben":true' | wc -l | tr -d ' ')
echo "kind: freigegebene Pässe ${anzahl}, Dauer $(( $(date +%s) - t0 )) s"
test "$anzahl" = 4
