"""BMEcat-Katalog mit ETIM-Merkmalen → Stammdaten → Verwaltungsschalen (AAS), RDF und Prüfungen des Produktpasses.

Liest einen Produktkatalog im Aufbau von BMEcat 2005 (XML, mit oder ohne Namensraum) und bildet jeden Artikel auf
dieselben Stammdaten ab, die sonst aus der Bestandsdatenbank kommen (wandler.quelle.Artikel, Hersteller). Danach
läuft alles wie bei der Datenbank: Teilmodelle nach IDTA, RDF nach Construct-X, alle Prüfungen (wandler.paesse).

Abbildung (Quelle → Feld des Produktpasses):
  * BMEcat: SUPPLIER_PID → Artikelnummer, INTERNATIONAL_PID (gtin) → GTIN, DESCRIPTION_SHORT → Bezeichnung,
    MANUFACTURER_TYPE_DESCR → Typ, Warengruppe (PRODUCT_TO_CATALOGGROUP_MAP → GROUP_NAME) → Produktfamilie,
    PRODUCT_LOGISTIC_DETAILS/COUNTRY_OF_ORIGIN → Ursprungsland, HEADER/SUPPLIER → Hersteller,
    USER_DEFINED_EXTENSIONS/UDX.PRODUKTPASS.GEAENDERT → letzte Änderung (sonst Erstellzeit des Katalogs).
  * ETIM (Merkmalsystem „ETIM-…“, Kennungen als Verweis, siehe ETIM unten): Aderzahl, Nennquerschnitt, Nennspannung
    U0/U, Leitermaterial, halogenfrei, Außendurchmesser, Gewicht, Brandverhalten nach EN 13501-6 (Klasse, Rauch,
    Abtropfen, Acidität).
  * PRODUKTPASS-LE-1.0 (eigenes Merkmalsystem, kein ETIM): Angaben der Leistungserklärung und CO2-Fußabdruck.
Jedes Merkmal im Katalog wird entweder abgebildet oder als „nicht abgebildet“ gemeldet; fehlt einem Artikel eine
Pflichtangabe, wird er nicht gewandelt und der Grund steht im Ergebnis.

Zahlen werden auf die Stellen des Datenmodells gerundet (wie die Spalten der Bestandsdatenbank: Querschnitt und
Durchmesser 2, Gewicht 1, CO2 3 Nachkommastellen), damit beide Quellen Feld für Feld vergleichbar sind.

    python -m wandler.bmecat daten/bmecat/kabel-beispiel.xml --ausgabe nachweis/<datum> [--vergleich-dsn mysql://…]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, fields
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .quelle import Artikel, Hersteller

# ETIM-Merkmale (ETIM 11.0, Klassen EC003248 „Power cable < 1 kV, for fixed installations“ und EC003249 „Data and
# communication cable“; Kennungen nachgesehen am 10.12.2026 im öffentlichen ETIM-Viewer). Nur die Kennung als Verweis.
ETIM = {
    "EF001792": "aderzahl",              # Number of cores
    "EF000060": "querschnitt_mm2",       # Nominal cross sectional area of conductor, mm²
    "EF001790": "_u0",                   # Nominal voltage U0, V
    "EF001615": "_u",                    # Nominal voltage U, V
    "EF001622": "leiter",                # Conductor material
    "EF016498": "halogenfrei",           # Halogen free according to IEC 60754-1
    "EF003921": "aussendurchmesser_mm",  # Outer diameter approx., mm
    "EF000167": "gewicht_kg_km",         # Weight, kg/km
    "EF011577": "brandklasse",           # Reaction-to-fire according to EN 13501-6: Class
    "EF011578": "rauch",                 # … Smoke production
    "EF011579": "tropfen",               # … Flaming droplets/particles
    "EF011580": "aciditaet",             # … Acidity
}
# Eigenes Merkmalsystem dieses Prototyps (Leistungserklärung nach Bauproduktenverordnung, CO2-Fußabdruck)
LE = {
    "LE_NUMMER": "dop_nummer", "LE_DATUM": "dop_datum", "HARMONISIERTE_NORM": "norm",
    "VERWENDUNGSZWECK": "verwendungszweck", "AVCP": "avcp", "NOTIFIZIERTE_STELLE": "notifizierte_stelle",
    "PCF_A1_A3": "pcf_kg_co2e_100m", "BAUJAHR": "baujahr",
}
# Werte von ETIM-Auswahlmerkmalen: im Beispiel als Klartext (die Wertkennungen EV… waren nicht frei nachprüfbar)
LEITER = {"Copper": "Cu", "Aluminium": "Al", "Kupfer": "Cu"}
STELLEN = {"querschnitt_mm2": "0.01", "aussendurchmesser_mm": "0.01", "gewicht_kg_km": "0.1", "pcf_kg_co2e_100m": "0.001"}
LAENDER_ALPHA3 = {"DE": "DEU", "AT": "AUT", "CH": "CHE", "NL": "NLD", "FR": "FRA", "PL": "POL"}
OPTIONAL = {"rauch", "tropfen", "aciditaet", "notifizierte_stelle"}


class KatalogFehler(ValueError):
    pass


def _lokal(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _kinder(e: ET.Element, name: str) -> list[ET.Element]:
    return [k for k in e if _lokal(k.tag) == name]


def _kind(e: ET.Element | None, name: str) -> ET.Element | None:
    if e is None:
        return None
    return next((k for k in e if _lokal(k.tag) == name), None)


def _text(e: ET.Element | None, *pfad: str) -> str | None:
    for name in pfad:
        e = _kind(e, name)
    return e.text.strip() if e is not None and e.text and e.text.strip() else None


def _alle(e: ET.Element, name: str) -> list[ET.Element]:
    return [k for k in e.iter() if _lokal(k.tag) == name]


@dataclass
class Ergebnis:
    hersteller: dict[int, Hersteller]
    artikel: list[Artikel]
    produkte: int
    merkmale: int = 0
    abgebildet: int = 0
    nicht_abgebildet: list[str] = field(default_factory=list)
    fehler: list[str] = field(default_factory=list)
    merkmalsysteme: list[str] = field(default_factory=list)

    def bericht(self) -> dict:
        return {"produkte": self.produkte, "gewandelt": len(self.artikel), "merkmale": self.merkmale,
                "merkmale_abgebildet": self.abgebildet, "merkmale_nicht_abgebildet": self.nicht_abgebildet,
                "fehler": self.fehler, "merkmalsysteme": self.merkmalsysteme}


def _hersteller(wurzel: ET.Element) -> Hersteller:
    lieferant = _kind(_kind(wurzel, "HEADER"), "SUPPLIER")
    if lieferant is None:
        raise KatalogFehler("HEADER/SUPPLIER fehlt")
    adresse = next((a for a in _kinder(lieferant, "ADDRESS") if a.get("type", "supplier") == "supplier"), None)
    strasse = _text(adresse, "STREET") or ""
    teile = re.fullmatch(r"(.+?)\s+(\d+\s*[a-zA-Z]?(?:-\d+)?)", strasse)
    land = _text(adresse, "COUNTRY_CODED") or ""
    return Hersteller(id=int(_text(lieferant, "SUPPLIER_ID") or 1), name=_text(lieferant, "SUPPLIER_NAME") or "",
                      strasse=teile.group(1) if teile else strasse, hausnummer=teile.group(2) if teile else "",
                      plz=_text(adresse, "ZIP") or "", ort=_text(adresse, "CITY") or "",
                      land=LAENDER_ALPHA3.get(land, land), bundesland=_text(adresse, "STATE") or "",
                      web=_text(adresse, "URL") or "")


def _erstellzeit(wurzel: ET.Element) -> datetime | None:
    kopf = _kind(wurzel, "HEADER")
    for dt_ in _alle(kopf if kopf is not None else wurzel, "DATETIME"):
        if dt_.get("type") == "generation_date" and _text(dt_, "DATE"):
            return datetime.fromisoformat(f"{_text(dt_, 'DATE')}T{_text(dt_, 'TIME') or '00:00:00'}")
    return None


def _zahl(wert: str, name: str) -> Decimal:
    try:
        d = Decimal(wert.replace(",", "."))
    except InvalidOperation as e:
        raise KatalogFehler(f"{name}: keine Zahl: {wert!r}") from e
    return d.quantize(Decimal(STELLEN[name])) if name in STELLEN else d


def _wert(name: str, roh: str | None):
    if roh is None or roh in ("None", "-"):
        return None
    if name in ("aderzahl", "baujahr"):
        return int(_zahl(roh, name))
    if name in STELLEN:
        return _zahl(roh, name)
    if name == "halogenfrei":
        if roh.lower() not in ("true", "false", "1", "0", "ja", "nein"):
            raise KatalogFehler(f"halogenfrei: kein Wahrheitswert: {roh!r}")
        return roh.lower() in ("true", "1", "ja")
    if name == "leiter":
        return LEITER.get(roh, roh)
    if name == "dop_datum":
        return date.fromisoformat(roh)
    return roh


def lesen(pfad: str | Path) -> Ergebnis:
    """Liest einen BMEcat-Katalog und bildet jeden Artikel auf die Stammdaten des Produktpasses ab."""
    wurzel = ET.parse(pfad).getroot()   # nur Elemente und Text; externe Entitäten löst expat nicht auf
    if _lokal(wurzel.tag) != "BMECAT":
        raise KatalogFehler(f"kein BMEcat-Katalog (Wurzel {_lokal(wurzel.tag)})")
    h = _hersteller(wurzel)
    erstellt = _erstellzeit(wurzel)
    katalog = _kind(wurzel, "T_NEW_CATALOG")
    if katalog is None:
        raise KatalogFehler("T_NEW_CATALOG fehlt")
    gruppen = {_text(g, "GROUP_ID"): _text(g, "GROUP_NAME") for g in _alle(katalog, "CATALOG_STRUCTURE")}
    zuordnung = {_text(m, "PROD_ID"): gruppen.get(_text(m, "CATALOG_GROUP_ID"))
                 for m in _kinder(katalog, "PRODUCT_TO_CATALOGGROUP_MAP")}
    produkte = _kinder(katalog, "PRODUCT")
    erg = Ergebnis({h.id: h}, [], len(produkte))
    systeme: set[str] = set()
    for p in produkte:
        nummer = _text(p, "SUPPLIER_PID") or "?"
        details = _kind(p, "PRODUCT_DETAILS")
        werte: dict = {
            "artikelnummer": nummer,
            "gtin": next((x.text.strip() for x in (_kinder(details, "INTERNATIONAL_PID") if details is not None else [])
                          if x.get("type") == "gtin" and x.text), None),
            "bezeichnung": _text(details, "DESCRIPTION_SHORT"),
            "typ": _text(details, "MANUFACTURER_TYPE_DESCR"),
            "produktfamilie": zuordnung.get(nummer),
            "ursprungsland": _text(p, "PRODUCT_LOGISTIC_DETAILS", "COUNTRY_OF_ORIGIN"),
            "hersteller_id": h.id,
        }
        geaendert = _text(p, "USER_DEFINED_EXTENSIONS", "UDX.PRODUKTPASS.GEAENDERT")
        werte["geaendert"] = datetime.fromisoformat(geaendert) if geaendert else erstellt
        try:
            for block in _kinder(p, "PRODUCT_FEATURES"):
                system = _text(block, "REFERENCE_FEATURE_SYSTEM_NAME") or ""
                systeme.add(f"{system} {_text(block, 'REFERENCE_FEATURE_GROUP_ID') or ''}".strip())
                tabelle = ETIM if system.upper().startswith("ETIM") else LE if system == "PRODUKTPASS-LE-1.0" else {}
                for merkmal in _kinder(block, "FEATURE"):
                    erg.merkmale += 1
                    name = _text(merkmal, "FNAME") or ""
                    if name not in tabelle:
                        erg.nicht_abgebildet.append(f"{nummer}: {system} {name}")
                        continue
                    erg.abgebildet += 1
                    werte[tabelle[name]] = _wert(tabelle[name], _text(merkmal, "FVALUE"))
            u0, u = werte.pop("_u0", None), werte.pop("_u", None)
            werte["nennspannung"] = f"{u0}/{u} V" if u0 and u else f"{u} V" if u else None
            fehlt = [f.name for f in fields(Artikel) if werte.get(f.name) is None and f.name not in OPTIONAL]
            if fehlt:
                raise KatalogFehler(f"Pflichtangaben fehlen: {', '.join(fehlt)}")
            erg.artikel.append(Artikel(**{f.name: werte.get(f.name) for f in fields(Artikel)}))
        except (KatalogFehler, ValueError) as e:
            erg.fehler.append(f"{nummer}: {e}")
    erg.artikel.sort(key=lambda a: a.artikelnummer)
    erg.merkmalsysteme = sorted(systeme)
    return erg


def wandeln(pfad: str | Path, ontologien: str, vergleich: tuple[dict, list] | None = None) -> tuple[dict, list]:
    """Katalog lesen, jeden Artikel in einen Produktpass wandeln und prüfen; optional Feldvergleich mit einer zweiten
    Quelle (z. B. der Bestandsdatenbank). Ergebnis: Bericht (für bmecat.json) und die Pässe."""
    from . import paesse, quelle

    erg = lesen(pfad)
    alle = paesse.alle(erg.hersteller, erg.artikel, ontologien)
    bericht = {"katalog": Path(pfad).name, "format": "BMEcat 2005 (Struktur), Merkmale ETIM 11.0 und PRODUKTPASS-LE-1.0",
               **erg.bericht(),
               "paesse": [{"id": p.id, "artikelnummer": p.artikel.artikelnummer, "freigegeben": p.freigegeben,
                           "teilmodelle": len(p.umgebung["submodels"]),
                           "nicht_bestanden": [b.pruefung for b in p.befunde if not b.bestanden]} for p in alle]}
    if vergleich is not None:
        bericht["vergleich"] = quelle.vergleichen(vergleich, (erg.hersteller, erg.artikel))
    return bericht, alle


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("katalog", type=Path)
    p.add_argument("--ausgabe", type=Path, required=True)
    p.add_argument("--ontologien", default=os.environ.get("ONTOLOGIEN", "upstream/constructx-ontologies"))
    p.add_argument("--vergleich-dsn", help="Bestandsdatenbank für den Feldvergleich (mysql://…)")
    a = p.parse_args(argv)
    vergleich = None
    if a.vergleich_dsn:
        from . import quelle
        vergleich = quelle.lesen(a.vergleich_dsn)
    bericht, alle = wandeln(a.katalog, a.ontologien, vergleich)
    a.ausgabe.mkdir(parents=True, exist_ok=True)
    (a.ausgabe / "bmecat.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=2, default=str))
    ziel = a.ausgabe / "bmecat-paesse"
    ziel.mkdir(exist_ok=True)
    for pass_ in alle:
        (ziel / f"{pass_.id}.aas.json").write_text(json.dumps(pass_.umgebung, ensure_ascii=False, indent=2))
        (ziel / f"{pass_.id}.ttl").write_text(pass_.turtle)
    print(f"{bericht['gewandelt']} von {bericht['produkte']} Artikeln gewandelt, {bericht['merkmale_abgebildet']} von "
          f"{bericht['merkmale']} Merkmalen abgebildet, {sum(x['freigegeben'] for x in bericht['paesse'])} Pässe "
          f"freigegeben" + (f", Vergleich: {bericht['vergleich']['felder']} Felder, "
                            f"{len(bericht['vergleich']['abweichungen'])} Abweichungen" if vergleich else ""))
    return 0 if bericht["gewandelt"] == bericht["produkte"] and not bericht["merkmale_nicht_abgebildet"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
