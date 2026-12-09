"""Dataspace Protocol TCK (Eclipse Dataspace TCK) gegen den Konnektor des Herstellers.

Zwei Schritte um den Lauf des TCK herum (datenraum/start.sh tck):
  python -m datenraum.tck vorbereiten --ordner /tck     Testdaten im Konnektor anlegen, Konfiguration schreiben
  python -m datenraum.tck auswerten --ordner /tck --ausgabe /nachweis
                                                        Konsolenausgabe des TCK je Test und Testgruppe auswerten

Was das TCK braucht und was der Ablauf dafür tut:
  * Datensätze mit festen Kennungen (CAT0101 …, ACN0101 …): legt vorbereiten im Konnektor an, mit offener Richtlinie
    und Prüfstatus „freigegeben“ (sonst weist die eigene Erweiterung sie ab).
  * Ein Token für jede DSP-Anfrage: Der Konnektor nimmt nur Anfragen von Mitgliedern an (DCP). vorbereiten holt darum
    beim Secure Token Service der Wallet des Elektrobetriebs ein Token (30 min gültig) für den Hersteller; das TCK
    schickt es unverändert mit. Das Token steht nur in der Konfiguration im Arbeitsordner, nie im Ergebnis.
  * Vereinbarungen mit festen Kennungen (ATP0101 …) für die Übertragungstests und Auslöse-Endpunkte für die Tests,
    in denen der Konnektor Verbraucher ist (CN_C, TP_C): gibt es in diesem Konnektor nicht; diese Tests scheitern
    erwartbar, das Ergebnis sagt es je Gruppe.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

from datenraum.ablauf import EDC, HERSTELLER, MGMT, BETRIEB, MEMBERSHIP, VAULT, VAULT_TOKEN, http, senden

DSP_URL = "http://provider-controlplane:9020/dsp/2025-1"
DSP_BASIS = "http://provider-controlplane:9020/dsp"
STS_BETRIEB = "http://consumer-wallet:9292/api/sts/token"
SCOPE = f"org.eclipse.dspace.dcp.vc.type:{MEMBERSHIP}:read"
CAT = {"CAT_01_01": "CAT0101", "CAT_01_02": "CAT0102"}
CN = ["01_01", "01_02", "01_03", "01_04", "02_01", "02_02", "02_03", "02_04", "02_05", "02_06", "02_07",
      "03_01", "03_02", "03_03", "03_04"]
GRUPPEN = {"MET": "Metadaten (Versionen)", "CAT": "Katalog", "CN": "Vertragsverhandlung, Konnektor als Anbieter",
           "TP": "Übertragung, Konnektor als Anbieter", "CN_C": "Vertragsverhandlung, Konnektor als Verbraucher",
           "TP_C": "Übertragung, Konnektor als Verbraucher"}


def b64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


def sts_token(audience: str) -> str:
    """Token des Elektrobetriebs aus dem Secure Token Service seiner Wallet (Client-Credentials, wie sein Konnektor)."""
    geheimnis = http("GET", f"{VAULT}/v1/secret/data/consumersecret",
                     kopf={"X-Vault-Token": VAULT_TOKEN})["data"]["data"]["content"]
    form = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": BETRIEB, "client_secret": geheimnis,
                                   "audience": audience, "bearer_access_scope": SCOPE}).encode()
    req = urllib.request.Request(STS_BETRIEB, data=form, method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=30) as antwort:
        return json.loads(antwort.read())["access_token"]


def vorbereiten(ordner: pathlib.Path) -> None:
    url, key = MGMT["hersteller"]
    kopf = {"x-api-key": key}
    offen = {"@context": "http://www.w3.org/ns/odrl.jsonld", "@type": "Set",
             "permission": [{"action": "use"}], "prohibition": [], "obligation": []}
    code, _ = senden("POST", f"{url}/v3/policydefinitions", {"@context": EDC, "@id": "tck-offen", "policy": offen}, kopf)
    assert code in (200, 409), code
    datensaetze = list(CAT.values()) + [f"ACN{n.replace('_', '')}" for n in CN]
    for d in datensaetze:
        senden("POST", f"{url}/v3/assets", {"@context": EDC, "@id": d, "properties": {
            "name": f"TCK-Datensatz {d}", "pruefstatus": "freigegeben"},
            "dataAddress": {"type": "HttpData", "baseUrl": "http://produktpass-dienst:8000/agb"}}, kopf)
        senden("POST", f"{url}/v3/contractdefinitions", {
            "@context": EDC, "@id": f"tck-{d}", "accessPolicyId": "tck-offen", "contractPolicyId": "tck-offen",
            "assetsSelector": [{"operandLeft": "https://w3id.org/edc/v0.0.1/ns/id", "operator": "=",
                                "operandRight": d}]}, kopf)
    zeilen = {
        "dataspacetck.debug": "false", "dataspacetck.ansi": "false", "dataspacetck.dsp.local.connector": "false",
        "dataspacetck.host": "0.0.0.0", "dataspacetck.port": "8083", "dataspacetck.callback.address": "http://tck:8083",
        "dataspacetck.dsp.connector.agent.id": HERSTELLER, "dataspacetck.dsp.connector.http.url": DSP_URL,
        "dataspacetck.dsp.connector.http.base.url": DSP_BASIS,
        "dataspacetck.dsp.connector.http.headers.authorization": "Bearer " + sts_token(HERSTELLER),
        "dataspacetck.dsp.default.wait": "15",   # Sekunden, die das TCK höchstens auf eine Antwort wartet
        # Pflichtangaben des TCK: Adressen, über die es den Konnektor als Verbraucher eine Verhandlung oder
        # Übertragung beginnen lässt. Einen solchen Auslöse-Endpunkt hat der Konnektor nicht (das wäre eine eigene
        # Erweiterung); die Tests CN_C und TP_C scheitern darum an dieser Stelle.
        "dataspacetck.dsp.connector.negotiation.initiate.url": "http://provider-controlplane:9010/kein-ausloeser",
        "dataspacetck.dsp.connector.transfer.initiate.url": "http://provider-controlplane:9010/kein-ausloeser",
    }
    zeilen.update({f"{k}_DATASETID": v for k, v in CAT.items()})
    for n in CN:
        d = f"ACN{n.replace('_', '')}"
        zeilen[f"CN_{n}_DATASETID"] = d
        zeilen[f"CN_{n}_OFFERID"] = f"{b64('tck-' + d)}:{b64(d)}:{b64('tck')}"
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "tck.properties").write_text("".join(f"{k}={v}\n" for k, v in zeilen.items()))
    print(f"TCK vorbereitet: {len(datensaetze)} Datensätze, Konfiguration in {ordner / 'tck.properties'}")


STATUS = re.compile(r"\]\s+(SUCCESSFUL|FAILED|ABORTED|SKIPPED|DISABLED):\s+((?:MET|CAT|CN_C|CN|TP_C|TP):\d{2}-\d{2})")
GESTARTET = re.compile(r"Started:\s+((?:MET|CAT|CN_C|CN|TP_C|TP):\d{2}-\d{2}):\s*(.*)$")
DETAIL = re.compile(r"\[((?:MET|CAT|CN_C|CN|TP_C|TP):\d{2}-\d{2}): [^\]]*\]\s*$")
ALS = {"SUCCESSFUL": "bestanden", "FAILED": "nicht bestanden", "ABORTED": "übersprungen", "SKIPPED": "übersprungen",
       "DISABLED": "übersprungen"}


def auswerten(ordner: pathlib.Path, ausgabe: pathlib.Path) -> int:
    log = (ordner / "tck.log").read_text(errors="replace")
    log = re.sub(r"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", "<token>", log)  # nie ein Token ablegen
    log = log[log.find("Running DSP TCK"):] if "Running DSP TCK" in log else log   # ohne die Ausgabe von docker pull
    zeilen = log.splitlines()
    tests: dict[str, dict] = {}
    for i, zeile in enumerate(zeilen):
        if m := GESTARTET.search(zeile):
            tests.setdefault(m.group(1), {"name": m.group(2).strip(), "status": "ohne Ergebnis"})
        if m := STATUS.search(zeile):
            tests.setdefault(m.group(2), {"name": ""})["status"] = ALS[m.group(1)]
        if (m := DETAIL.search(zeile)) and i + 1 < len(zeilen):
            grund = re.sub(r"^\[[^\]]*\]\s*", "", zeilen[i + 1]).strip()
            tests.setdefault(m.group(1), {"name": "", "status": "ohne Ergebnis"})["grund"] = grund[:200]
    gruppen = {}
    for kennung, test in sorted(tests.items()):
        g = kennung.split(":")[0]
        e = gruppen.setdefault(g, {"gruppe": GRUPPEN.get(g, g), "bestanden": 0, "nicht bestanden": 0,
                                   "übersprungen": 0, "ohne Ergebnis": 0, "tests": {}})
        e[test["status"]] += 1
        e["tests"][kennung] = test
    bericht = {"erzeugt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "werkzeug": "Eclipse Dataspace TCK (dsp-tck) v1.0.3, Dataspace Protocol 2025-1",
               "gegen": f"Konnektor des Herstellers ({DSP_URL})",
               "tests": len(tests),
               "summe": {s: sum(g[s] for g in gruppen.values())
                         for s in ("bestanden", "nicht bestanden", "übersprungen", "ohne Ergebnis")},
               "gruppen": gruppen}
    ausgabe.mkdir(parents=True, exist_ok=True)
    (ausgabe / "dsp-tck.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=2))
    (ausgabe / "dsp-tck.log").write_text(log)
    print(json.dumps(bericht["summe"], ensure_ascii=False), {g: (v["bestanden"], v["nicht bestanden"]) for g, v in gruppen.items()})
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("schritt", choices=["vorbereiten", "auswerten"])
    p.add_argument("--ordner", type=pathlib.Path, default=pathlib.Path("/tck"))
    p.add_argument("--ausgabe", type=pathlib.Path, default=pathlib.Path("/nachweis"))
    a = p.parse_args(argv)
    if a.schritt == "vorbereiten":
        vorbereiten(a.ordner)
        return 0
    return auswerten(a.ordner, a.ausgabe)


if __name__ == "__main__":
    sys.exit(main())
