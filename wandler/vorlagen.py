"""IDTA-Teilmodellvorlagen füllen: Werte setzen, leere optionale Elemente entfernen, fehlende Pflichtangaben melden.

Die Vorlagen liegen unverändert in vorlagen/idta/ (CC BY 4.0). Alle Kennungen (semanticId, IRDI) kommen aus ihnen.
Werte werden über idShort-Pfade gesetzt, z. B. "ManufacturerName" oder "AddressInformation". Für Listen
(SubmodelElementList) ist der Wert eine Python-Liste: Einträge sind Texte (Liste von Properties) oder dicts mit
den Werten der Kinder (Liste von Collections).
"""
from __future__ import annotations

import copy
import json
from functools import lru_cache
from pathlib import Path

VORLAGEN = Path(__file__).resolve().parent.parent / "vorlagen" / "idta"
KARDINALITAET = {"SMT/Cardinality", "Cardinality", "Multiplicity"}
PFLICHT = {"One", "OneToMany"}


@lru_cache(maxsize=None)
def lade(dateiname: str) -> dict:
    return json.loads((VORLAGEN / dateiname).read_text(encoding="utf-8"))


def submodell(dateiname: str) -> dict:
    return copy.deepcopy(lade(dateiname)["submodels"][0])


def kardinalitaet(element: dict) -> str:
    for q in element.get("qualifiers") or []:
        if q.get("type") in KARDINALITAET:
            return q.get("value", "One")
    return "One"


def _ohne_smt(element: dict) -> None:
    """Vorlagen-Qualifier (SMT/…) gehören nicht in eine Instanz."""
    rest = [q for q in element.get("qualifiers") or [] if not str(q.get("type", "")).startswith("SMT/")
            and q.get("type") not in KARDINALITAET]
    if rest:
        element["qualifiers"] = rest
    else:
        element.pop("qualifiers", None)


def _sprachtexte(wert) -> list[dict]:
    if isinstance(wert, dict):
        return [{"language": s, "text": t} for s, t in wert.items()]
    return [{"language": "de", "text": str(wert)}]


class Fueller:
    def __init__(self, werte: dict):
        self.werte = werte
        self.luecken: list[str] = []

    def elemente(self, liste: list[dict], pfad: str, werte: dict) -> list[dict]:
        aus = []
        for el in liste or []:
            neu = self.element(el, pfad, werte)
            if neu is not None:
                aus.append(neu)
        return aus

    def element(self, vorlage: dict, pfad: str, werte: dict) -> dict | None:
        el = copy.deepcopy(vorlage)
        karte = kardinalitaet(el)
        _ohne_smt(el)
        name = el.get("idShort")
        p = f"{pfad}.{name}" if pfad and name else (name or pfad)
        schluessel = name if name is not None else ""
        hat = schluessel in werte and werte[schluessel] not in (None, "", [])
        art = el["modelType"]
        if art == "Property":
            if hat:
                el["value"] = str(werte[schluessel])
                return el
        elif art == "MultiLanguageProperty":
            if hat:
                el["value"] = _sprachtexte(werte[schluessel])
                return el
        elif art == "File":
            if hat:
                el["value"], el["contentType"] = werte[schluessel]
                return el
        elif art == "SubmodelElementCollection":
            wert = werte.get(schluessel)
            if isinstance(wert, list) and wert and isinstance(wert[0], dict) and "modelType" in wert[0]:
                el["value"] = wert          # fertige Elemente (Drop-in, z. B. Anschrift aus IDTA 02002)
                return el
            kinder = self.elemente(el.get("value") or [], p, wert if isinstance(wert, dict) else {})
            if kinder:
                el["value"] = kinder
                return el
        elif art == "SubmodelElementList":
            eintraege = werte.get(schluessel)
            muster = (el.get("value") or [None])[0]
            if eintraege and muster is not None:
                el["value"] = []
                for i, e in enumerate(eintraege):
                    if isinstance(e, dict):
                        neu = self._collection_eintrag(muster, f"{p}[{i}]", e)
                    else:
                        neu = copy.deepcopy(muster)
                        _ohne_smt(neu)
                        neu["value"] = str(e)
                    if neu is not None:
                        el["value"].append(neu)
                if el["value"]:
                    return el
        else:
            if hat:
                el["value"] = werte[schluessel]
                return el
        if karte in PFLICHT:
            self.luecken.append(p)
        return None

    def _collection_eintrag(self, muster: dict, pfad: str, werte: dict) -> dict | None:
        el = copy.deepcopy(muster)
        _ohne_smt(el)
        kinder = self.elemente(el.get("value") or [], pfad, werte)
        if not kinder:
            return None
        el["value"] = kinder
        return el


def fuellen(dateiname: str, sm_id: str, werte: dict) -> tuple[dict, list[str]]:
    """Füllt das Teilmodell der Vorlage. Gibt (Teilmodell, fehlende Pflichtangaben) zurück."""
    sm = submodell(dateiname)
    sm["id"] = sm_id
    sm["kind"] = "Instance"
    _ohne_smt(sm)
    f = Fueller(werte)
    sm["submodelElements"] = f.elemente(sm.get("submodelElements") or [], sm.get("idShort", ""), werte)
    return sm, f.luecken


def kontakt_elemente(werte: dict[str, str]) -> list[dict]:
    """Anschrift als Elemente aus IDTA 02002 (Contact Information), für das Typenschild."""
    vorlage = lade("IDTA-02002-1-0-4_ContactInformation.json")["submodels"][0]["submodelElements"][0]["value"]
    nach_name = {e["idShort"]: e for e in vorlage}
    aus = []
    for name, text in werte.items():
        el = copy.deepcopy(nach_name[name])
        _ohne_smt(el)
        el["value"] = _sprachtexte(text)
        aus.append(el)
    return aus
