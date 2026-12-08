"""Stammdaten aus der Bestandsplattform lesen und als Python-Objekte bereitstellen.

Zwei Quellen mit demselben Ergebnis:
  * db:   direkt aus der Datenbank (MySQL/MariaDB), lesen(dsn)
  * rest: über den REST-Adapter der Plattform (adapter-php/, PHP 8.4), lesen_rest(basis)
vergleichen() prüft Feld für Feld, dass beide dasselbe liefern.
"""
from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass, fields
from datetime import date, datetime
from decimal import Decimal
from urllib.parse import unquote, urlparse


@dataclass(frozen=True)
class Hersteller:
    id: int
    name: str
    strasse: str
    hausnummer: str
    plz: str
    ort: str
    land: str          # ISO 3166-1 alpha-3
    bundesland: str    # ISO 3166-2
    web: str


@dataclass(frozen=True)
class Artikel:
    artikelnummer: str
    gtin: str
    bezeichnung: str
    produktfamilie: str
    typ: str
    norm: str
    verwendungszweck: str
    brandklasse: str
    rauch: str | None
    tropfen: str | None
    aciditaet: str | None
    avcp: str
    notifizierte_stelle: str | None
    dop_nummer: str
    dop_datum: date
    aderzahl: int
    querschnitt_mm2: Decimal
    nennspannung: str
    leiter: str
    halogenfrei: bool
    aussendurchmesser_mm: Decimal
    gewicht_kg_km: Decimal
    pcf_kg_co2e_100m: Decimal
    ursprungsland: str
    baujahr: int
    geaendert: datetime
    hersteller_id: int

    @property
    def id(self) -> str:
        """Kurze, URL-taugliche Kennung, z. B. 'mk-nymj-3x15'."""
        return re.sub(r"[^a-z0-9-]+", "-", self.artikelnummer.lower()).strip("-")

    @property
    def brandverhalten(self) -> str:
        """Klasse nach EN 13501-6 wie in der Leistungserklärung, z. B. 'Cca-s1,d1,a1' oder 'Eca'."""
        zusatz = ",".join(z for z in (self.rauch, self.tropfen, self.aciditaet) if z)
        return f"{self.brandklasse}-{zusatz}" if zusatz else self.brandklasse

    @property
    def gtin14(self) -> str:
        return self.gtin.zfill(14)


def gtin_gueltig(gtin: str) -> bool:
    """Prüfziffer nach GS1 (Gewichte 3/1 von rechts)."""
    if not re.fullmatch(r"\d{8}|\d{12}|\d{13}|\d{14}", gtin or ""):
        return False
    ziffern = [int(z) for z in gtin]
    summe = sum(z * (3 if i % 2 == 0 else 1) for i, z in enumerate(reversed(ziffern[:-1])))
    return (10 - summe % 10) % 10 == ziffern[-1]


def _bool(wert) -> bool:
    return bool(int(wert)) if not isinstance(wert, bool) else wert


def _aus_zeile(cls, zeile: dict):
    werte = {}
    for f in fields(cls):
        v = zeile[f.name]
        if f.type in ("bool",) or f.name == "halogenfrei":
            v = _bool(v)
        werte[f.name] = v
    return cls(**werte)


def lesen(dsn: str) -> tuple[dict[int, Hersteller], list[Artikel]]:
    """Liest Hersteller und Artikel. dsn: mysql://nutzer:passwort@host:port/datenbank"""
    import pymysql  # erst hier, damit Tests ohne Datenbank laufen

    u = urlparse(dsn)
    verbindung = pymysql.connect(host=u.hostname, port=u.port or 3306, user=unquote(u.username or ""),
                                 password=unquote(u.password or ""), database=u.path.lstrip("/"),
                                 charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor)
    with verbindung:
        with verbindung.cursor() as c:
            c.execute("SELECT * FROM hersteller ORDER BY id")
            hersteller = {z["id"]: _aus_zeile(Hersteller, z) for z in c.fetchall()}
            c.execute("SELECT * FROM artikel ORDER BY artikelnummer")
            artikel = [_aus_zeile(Artikel, z) for z in c.fetchall()]
    return hersteller, artikel


# JSON des REST-Adapters → Python-Typ (Dezimalzahlen kommen als Text, damit sie exakt bleiben)
_AUS_JSON = {"Decimal": Decimal, "date": date.fromisoformat, "datetime": datetime.fromisoformat}


def _aus_json(cls, obj: dict):
    namen = [f.name for f in fields(cls)]
    if set(obj) != set(namen):
        raise ValueError(f"{cls.__name__}: Felder weichen ab: fehlen {sorted(set(namen) - set(obj))}, "
                         f"zu viel {sorted(set(obj) - set(namen))}")
    werte = {}
    for f in fields(cls):
        v = obj[f.name]
        typ = str(f.type).replace(" | None", "")
        werte[f.name] = _AUS_JSON[typ](v) if v is not None and typ in _AUS_JSON else v
    return cls(**werte)


def aus_rest(daten: list[dict]) -> tuple[dict[int, Hersteller], list[Artikel]]:
    """Antwort von GET /api/artikel (je Artikel mit eingebettetem Hersteller) → (Hersteller, Artikel)."""
    hersteller: dict[int, Hersteller] = {}
    artikel = []
    for zeile in daten:
        h = _aus_json(Hersteller, zeile["hersteller"])
        hersteller[h.id] = h
        artikel.append(_aus_json(Artikel, {k: v for k, v in zeile.items() if k != "hersteller"}))
    return hersteller, sorted(artikel, key=lambda a: a.artikelnummer)


def lesen_rest(basis: str) -> tuple[dict[int, Hersteller], list[Artikel]]:
    """Liest dieselben Stammdaten über den REST-Adapter der Bestandsplattform: GET <basis>/api/artikel."""
    req = urllib.request.Request(f"{basis.rstrip('/')}/api/artikel", headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as antwort:
        return aus_rest(json.load(antwort))


def vergleichen(a: tuple[dict, list], b: tuple[dict, list]) -> dict:
    """Feld für Feld: dieselben Datensätze, in jedem Feld derselbe Wert mit demselben Typ.

    a, b: (Hersteller, Artikel) wie von lesen() und lesen_rest(). Ergebnis mit der Zahl der verglichenen Felder und
    jeder Abweichung als Text (leer, wenn alles gleich ist).
    """
    (ha, aa), (hb, ab) = a, b
    na, nb = {x.artikelnummer: x for x in aa}, {x.artikelnummer: x for x in ab}
    paare = [(f"Hersteller {k}", ha.get(k), hb.get(k)) for k in sorted(set(ha) | set(hb))]
    paare += [(f"Artikel {k}", na.get(k), nb.get(k)) for k in sorted(set(na) | set(nb))]
    felder, abweichungen = 0, []
    for name, x, y in paare:
        if x is None or y is None:
            abweichungen.append(f"{name}: fehlt {'in der zweiten Quelle' if y is None else 'in der ersten Quelle'}")
            continue
        for f in fields(x):
            felder += 1
            u, v = getattr(x, f.name), getattr(y, f.name)
            if type(u) is not type(v) or repr(u) != repr(v):
                abweichungen.append(f"{name}.{f.name}: {u!r} ≠ {v!r}")
    return {"artikel": len(set(na) | set(nb)), "hersteller": len(set(ha) | set(hb)), "felder": felder,
            "abweichungen": abweichungen}
