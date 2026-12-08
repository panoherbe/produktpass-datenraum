"""Quelle rest ohne Netz: JSON des PHP-Adapters → dieselben Objekte wie aus der Datenbank; der Feldvergleich findet
jede Abweichung in Wert, Schreibweise und Typ."""
from __future__ import annotations

from dataclasses import asdict, replace
from datetime import date, datetime
from decimal import Decimal

import pytest

from wandler import quelle

HERSTELLER = quelle.Hersteller(1, "Musterkabelwerk GmbH (Beispiel)", "Kupferweg", "7", "59000", "Musterstadt", "DEU",
                               "DE-NW", "https://hersteller.example")
ECA = quelle.Artikel(
    "MK-NYMJ-3X15", "4012345000016", "NYM-J 3x1,5 mm²", "Mantelleitungen", "NYM-J", "EN 50575:2014+A1:2016",
    "Stromversorgung in Gebäuden", "Eca", None, None, None, "3", "0000", "LE-2026-0101", date(2026, 3, 2), 3,
    Decimal("1.50"), "300/500 V", "Cu", False, Decimal("8.60"), Decimal("125.0"), Decimal("14.200"), "DE", 2026,
    datetime(2026, 11, 20, 9, 12), 1)


def als_json(a: quelle.Artikel) -> dict:
    """So liefert der PHP-Adapter einen Artikel: Dezimalzahlen als Text, Datum und Zeitpunkt nach ISO 8601."""
    d = {k: (str(v) if isinstance(v, Decimal) else v.isoformat() if isinstance(v, (date, datetime)) else v)
         for k, v in asdict(a).items()}
    return {**d, "hersteller": asdict(HERSTELLER)}


def test_json_des_adapters_ergibt_dieselben_objekte():
    hersteller, artikel = quelle.aus_rest([als_json(ECA)])
    assert artikel == [ECA] and hersteller == {1: HERSTELLER}
    assert artikel[0].geaendert == datetime(2026, 11, 20, 9, 12) and artikel[0].rauch is None
    assert quelle.vergleichen(({1: HERSTELLER}, [ECA]), (hersteller, artikel)) == {
        "artikel": 1, "hersteller": 1, "felder": 36, "abweichungen": []}


@pytest.mark.parametrize("aenderung, erwartet", [
    ({"baujahr": "2026"}, "baujahr: 2026 ≠ '2026'"),                                  # Typ
    ({"querschnitt_mm2": Decimal("1.5")}, "querschnitt_mm2"),                        # Schreibweise
    ({"halogenfrei": 0}, "halogenfrei: False ≠ 0"),                                  # bool gegen int
    ({"rauch": "s1"}, "rauch: None ≠ 's1'"),                                         # Wert
])
def test_feldvergleich_findet_jede_abweichung(aenderung, erwartet):
    v = quelle.vergleichen(({1: HERSTELLER}, [ECA]), ({1: HERSTELLER}, [replace(ECA, **aenderung)]))
    assert len(v["abweichungen"]) == 1 and erwartet in v["abweichungen"][0], v


def test_fehlender_artikel_und_fehlendes_feld():
    v = quelle.vergleichen(({1: HERSTELLER}, [ECA]), ({1: HERSTELLER}, []))
    assert v["abweichungen"] == ["Artikel MK-NYMJ-3X15: fehlt in der zweiten Quelle"]
    unvollstaendig = als_json(ECA)
    del unvollstaendig["gtin"]
    with pytest.raises(ValueError, match="gtin"):
        quelle.aus_rest([unvollstaendig])
