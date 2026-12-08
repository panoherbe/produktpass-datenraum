"""Produktpass-Dienst des Herstellers: liest die Bestandsplattform, wandelt, prüft, stellt bereit.

Hinter dem Konnektor des Herstellers: Die Data Plane ruft /aas/<id> ab, wenn ein Betrieb einen Vertrag hat.
Die Oberfläche (/, /pass/<id>) zeigt dem Hersteller, was geprüft und freigegeben ist.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse

from wandler import gaiax, paesse, quelle

from . import seiten

DSN = os.environ.get("BESTAND_DSN", "mysql://produktpass:nur-lokal-im-testnetz@bestand-db:3306/bestand")
# Woher die Stammdaten kommen: db (direkt aus MySQL/MariaDB) oder rest (REST-Adapter der Plattform, adapter-php/)
QUELLE = os.environ.get("QUELLE", "db")
REST = os.environ.get("BESTAND_REST", "http://adapter-php:8080")
ONTOLOGIEN = os.environ.get("ONTOLOGIEN", "/upstream/constructx-ontologies")
NACHWEIS = Path(os.environ.get("NACHWEIS", "/nachweis"))

app = FastAPI(title="Produktpass-Dienst", version="0.1.0", docs_url="/api/docs", redoc_url=None)
_stand: dict = {"paesse": [], "geladen": None, "sekunden": None, "fehler": None}
_sperre = threading.Lock()


def stammdaten():
    if QUELLE == "rest":
        return quelle.lesen_rest(REST)
    if QUELLE == "db":
        return quelle.lesen(DSN)
    raise ValueError(f"QUELLE={QUELLE!r}: erlaubt sind db und rest")


def quelle_text() -> dict:
    """Welche Quelle gilt, ohne Zugangsdaten."""
    if QUELLE == "rest":
        return {"quelle": "rest", "adresse": f"{REST.rstrip('/')}/api/artikel"}
    u = urlparse(DSN)
    return {"quelle": QUELLE, "adresse": f"{u.hostname}:{u.port or 3306}{u.path}"}


def laden(versuche: int = 30) -> None:
    for i in range(versuche):
        try:
            t0 = time.perf_counter()
            hersteller, artikel = stammdaten()
            liste = paesse.alle(hersteller, artikel, ONTOLOGIEN)
            with _sperre:
                _stand.update(paesse=liste, geladen=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                              sekunden=round(time.perf_counter() - t0, 2), fehler=None)
            return
        except Exception as e:  # noqa: BLE001 - Datenbank startet evtl. noch
            _stand["fehler"] = str(e)[:300]
            time.sleep(min(2 + i, 5))


@app.on_event("startup")
def start() -> None:
    threading.Thread(target=laden, daemon=True).start()


def _pass(pid: str, nur_freigegeben: bool = True):
    p = next((x for x in _stand["paesse"] if x.id == pid), None)
    if p is None:
        raise HTTPException(404, "Kein Produktpass mit dieser Kennung")
    if nur_freigegeben and not p.freigegeben:
        raise HTTPException(409, "Produktpass nicht freigegeben: Prüfung nicht bestanden")
    return p


@app.get("/lebt")
def lebt():
    """Lebt der Prozess? (Kubernetes-Liveness; unabhängig davon, ob die Pässe schon geladen sind)"""
    return {"lebt": True}


@app.get("/gesund")
def gesund():
    """Bereit erst, wenn die Pässe geladen und geprüft sind (Kubernetes-Readiness, Docker-Healthcheck)."""
    stand = {"geladen": _stand["geladen"], "paesse": len(_stand["paesse"]), "fehler": _stand["fehler"], **quelle_text()}
    return JSONResponse(stand, status_code=200 if _stand["paesse"] else 503)


@app.get("/api/paesse")
def liste(alle: bool = False):
    return [p.kurz() for p in _stand["paesse"] if alle or p.freigegeben]


@app.post("/api/neu")
def neu_laden():
    laden(versuche=1)
    return {"geladen": _stand["geladen"], "sekunden": _stand["sekunden"],
            "freigegeben": sum(p.freigegeben for p in _stand["paesse"]), "gesamt": len(_stand["paesse"])}


@app.get("/aas/{pid}")
def verwaltungsschale(pid: str):
    return JSONResponse(_pass(pid).umgebung)


@app.get("/aas/{pid}/rdf")
def turtle(pid: str):
    return PlainTextResponse(_pass(pid).turtle, media_type="text/turtle")


@app.get("/aas/{pid}/submodels/{name}")
def teilmodell(pid: str, name: str):
    sm = next((s for s in _pass(pid).umgebung["submodels"] if s["idShort"] == name), None)
    if sm is None:
        raise HTTPException(404, "Kein Teilmodell mit diesem Namen")
    return JSONResponse(sm)


@app.get("/api/pruefbericht")
def pruefbericht():
    """Beispiel für ein Angebot, das nur Prüfstellen sehen dürfen (Inhalt erfunden)."""
    return {"titel": "Prüfbericht Brandverhalten (Beispiel, erfunden)", "hinweis": "nur für Prüfstellen"}


@app.get("/gaia-x/selbstbeschreibung.jsonld")
def gaia_x():
    """Gaia-X-Selbstbeschreibung (Teilnehmer, Dienstangebot, Ressource); geprüft mit python -m wandler.gaiax."""
    return JSONResponse(gaiax.selbstbeschreibung(), media_type="application/ld+json")


@app.get("/agb", response_class=PlainTextResponse)
def agb():
    """Nutzungsbedingungen, auf die die Selbstbeschreibung mit SHA-256 verweist."""
    return gaiax.AGB_TEXT.decode()


@app.get("/", response_class=HTMLResponse)
def uebersicht():
    return seiten.uebersicht(_stand, quelle_text())


@app.get("/pass/{pid}", response_class=HTMLResponse)
def pass_seite(pid: str):
    return seiten.pass_seite(_pass(pid, nur_freigegeben=False))


@app.get("/ablauf", response_class=HTMLResponse)
def ablauf_seite():
    dateien = sorted(NACHWEIS.glob("**/ablauf.json")) if NACHWEIS.exists() else []
    bericht = json.loads(dateien[-1].read_text()) if dateien else None
    gx = dateien[-1].parent / "gaia-x-pruefung.json" if dateien else None
    gaia_x = json.loads(gx.read_text()) if gx and gx.exists() else None
    return seiten.ablauf_seite(bericht, gaia_x)
