"""Dataspace Protocol TCK (Eclipse Dataspace TCK) gegen den Konnektor des Herstellers.

Zwei Schritte um den Lauf des TCK herum (datenraum/start.sh tck):
  python -m datenraum.tck vorbereiten --ordner /tck     Testdaten im Konnektor anlegen, Konfiguration schreiben
  python -m datenraum.tck auswerten --ordner /tck --ausgabe /nachweis
                                                        Konsolenausgabe des TCK je Test und Testgruppe auswerten

Was das TCK braucht (README des TCK, Abschnitt 2) und was der Lauf dafür tut:
  * Datensätze, Angebote und Vereinbarungen mit festen Kennungen (CAT0101, ACN0101 …, Angebot CD123:ACN0101:456,
    Vereinbarungen ATP0101 …, ATPC0101 …) und Wächter, die den Konnektor je Testfall die Schritte gehen lassen, die
    das TCK erwartet (eigenes Angebot, Abbruch, Abschluss, Pause): legt die Erweiterung edc-tck/ im Konnektor des
    Herstellers an, übernommen aus Eclipse EDC (Herkunft und Änderungen: edc-tck/HERKUNFT.md). Sie ist nur für den Lauf
    des TCK eingeschaltet (datenraum/start.sh tck startet die Control Plane dafür mit PRODUKTPASS_TCK=true neu und
    danach wieder ohne).
  * Auslöse-Endpunkte, über die das TCK den Konnektor als Verbraucher eine Verhandlung oder Übertragung beginnen lässt
    (CN_C, TP_C): ebenfalls aus edc-tck/, nur im Docker-Netz (provider-controlplane:8687/tck).
  * Ein Token für jede DSP-Anfrage: Der Konnektor nimmt nur Anfragen von Mitgliedern an (DCP). vorbereiten holt darum
    beim Secure Token Service der Wallet des Elektrobetriebs ein Token (30 min gültig) für den Hersteller; das TCK
    schickt es unverändert mit. Das Token steht nur in der Konfiguration im Arbeitsordner, nie im Ergebnis. Anders als
    im Testaufbau von EDC selbst bleibt die Anmeldung also eingeschaltet; der Konnektor kennt das TCK unter der DID
    des Elektrobetriebs.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

from datenraum.ablauf import BETRIEB, HERSTELLER, MEMBERSHIP, VAULT, VAULT_TOKEN, http

DSP_URL = "http://provider-controlplane:9020/dsp/2025-1"
DSP_BASIS = "http://provider-controlplane:9020/dsp"
STS_BETRIEB = "http://consumer-wallet:9292/api/sts/token"
SCOPE = f"org.eclipse.dspace.dcp.vc.type:{MEMBERSHIP}:read"
TCK_API = "http://provider-controlplane:8687/tck"   # Auslöse-Endpunkte aus edc-tck/ (nur im Docker-Netz)
CAT = {"CAT_01_01": "CAT0101", "CAT_01_02": "CAT0102", "CAT_01_03": "CAT0103"}
CN = ["01_01", "01_02", "01_03", "01_04", "02_01", "02_02", "02_03", "02_04", "02_05", "02_06", "02_07",
      "03_01", "03_02", "03_03", "03_04"]
CN_C = ["01_01", "01_02", "01_03", "01_04", "02_01", "02_02", "02_03", "02_04", "02_05", "02_06",
        "03_01", "03_02", "03_03", "03_04", "03_05", "03_06"]
TP = ["01_01", "01_02", "01_03", "01_04", "01_05", "02_01", "02_02", "02_03", "02_04", "02_05",
      "03_01", "03_02", "03_03", "03_04", "03_05", "03_06"]
GRUPPEN = {"MET": "Metadaten (Versionen)", "CAT": "Katalog", "CN": "Vertragsverhandlung, Konnektor als Anbieter",
           "TP": "Übertragung, Konnektor als Anbieter", "CN_C": "Vertragsverhandlung, Konnektor als Verbraucher",
           "TP_C": "Übertragung, Konnektor als Verbraucher"}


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
    """Schreibt die Konfiguration des TCK; Testdaten, Wächter und Auslöse-Endpunkte bringt edc-tck/ im Konnektor mit."""
    zeilen = {
        "dataspacetck.debug": "false", "dataspacetck.ansi": "false", "dataspacetck.dsp.local.connector": "false",
        "dataspacetck.host": "0.0.0.0", "dataspacetck.port": "8083", "dataspacetck.callback.address": "http://tck:8083",
        "dataspacetck.dsp.connector.agent.id": HERSTELLER, "dataspacetck.dsp.connector.http.url": DSP_URL,
        "dataspacetck.dsp.connector.http.base.url": DSP_BASIS,
        "dataspacetck.dsp.connector.http.headers.authorization": "Bearer " + sts_token(HERSTELLER),
        "dataspacetck.dsp.default.wait": "15",   # Sekunden, die das TCK höchstens auf eine Antwort wartet
        "dataspacetck.dsp.connector.negotiation.initiate.url": f"{TCK_API}/negotiations/requests",
        "dataspacetck.dsp.connector.transfer.initiate.url": f"{TCK_API}/transfers/requests",
    }
    zeilen.update({f"{k}_DATASETID": v for k, v in CAT.items()})
    for n in CN:
        zeilen[f"CN_{n}_DATASETID"] = f"ACN{n.replace('_', '')}"
        zeilen[f"CN_{n}_OFFERID"] = f"CD123:ACN{n.replace('_', '')}:456"
    for n in CN_C:
        zeilen[f"CN_C_{n}_DATASETID"] = f"ACNC{n.replace('_', '')}"
    for n in TP:
        for gruppe, kennung in (("TP", "ATP"), ("TP_C", "ATPC")):
            zeilen[f"{gruppe}_{n}_AGREEMENTID"] = f"{kennung}{n.replace('_', '')}"
            zeilen[f"{gruppe}_{n}_FORMAT"] = "HttpData-PULL"
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "tck.properties").write_text("".join(f"{k}={v}\n" for k, v in zeilen.items()))
    print(f"TCK vorbereitet: Konfiguration mit {len(zeilen)} Einträgen in {ordner / 'tck.properties'}")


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
