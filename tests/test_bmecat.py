"""BMEcat-Katalog mit ETIM-Merkmalen → Stammdaten → Produktpass. Beispielkatalog: daten/bmecat/kabel-beispiel.xml
(erfundene Beispieldaten, dieselben fünf Artikel wie in daten/bestand.sql)."""
from __future__ import annotations

import os
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from wandler import bmecat, quelle

REPO = Path(__file__).resolve().parents[1]
KATALOG = REPO / "daten/bmecat/kabel-beispiel.xml"
ONTOLOGIEN = os.environ.get("ONTOLOGIEN", str(REPO / "upstream/constructx-ontologies"))

HERSTELLER = quelle.Hersteller(1, "Musterkabelwerk GmbH (Beispiel)", "Kupferweg", "7", "59000", "Musterstadt", "DEU",
                               "DE-NW", "https://hersteller.example")
VERWENDUNG = "Stromversorgung in Gebäuden und anderen Bauwerken mit Anforderungen an das Brandverhalten"
# So steht der Artikel in daten/bestand.sql
NYMJ_3X15 = quelle.Artikel(
    "MK-NYMJ-3X15", "4012345000016", "NYM-J 3x1,5 mm²", "Mantelleitungen", "NYM-J", "EN 50575:2014+A1:2016",
    VERWENDUNG, "Eca", None, None, None, "3", "0000", "LE-2026-0101", date(2026, 3, 2), 3, Decimal("1.50"),
    "300/500 V", "Cu", False, Decimal("8.60"), Decimal("125.0"), Decimal("14.200"), "DE", 2026,
    datetime(2026, 11, 20, 9, 12), 1)


def test_beispielkatalog_alle_artikel_und_merkmale():
    erg = bmecat.lesen(KATALOG)
    assert (erg.produkte, len(erg.artikel), erg.fehler) == (5, 5, [])
    assert erg.merkmale == erg.abgebildet == 99 and erg.nicht_abgebildet == []
    assert erg.merkmalsysteme == ["ETIM-11.0 EC003248", "ETIM-11.0 EC003249", "PRODUKTPASS-LE-1.0 LEISTUNGSERKLAERUNG"]
    assert erg.hersteller == {1: HERSTELLER}


def test_artikel_feld_fuer_feld_wie_in_der_datenbank():
    artikel = {a.artikelnummer: a for a in bmecat.lesen(KATALOG).artikel}
    assert quelle.vergleichen(({1: HERSTELLER}, [NYMJ_3X15]), ({1: HERSTELLER}, [artikel["MK-NYMJ-3X15"]])) == {
        "artikel": 1, "hersteller": 1, "felder": 36, "abweichungen": []}
    cat7, fehler = artikel["MK-CAT7-4X2"], artikel["MK-NYMJ-5X25"]
    assert (cat7.nennspannung, cat7.brandverhalten, cat7.produktfamilie, cat7.querschnitt_mm2) == (
        "72 V", "Dca-s2,d2,a1", "Datenkabel", Decimal("0.25"))
    assert (fehler.brandverhalten, fehler.avcp) == ("Eca-s1", "1+")   # der eingespielte Fehler kommt mit


def _abgewandelt(tmp_path: Path, alt: str, neu: str, anzahl: int = 1) -> Path:
    text = KATALOG.read_text(encoding="utf-8")
    assert text.count(alt) >= 1
    ziel = tmp_path / "katalog.xml"
    ziel.write_text(text.replace(alt, neu, anzahl), encoding="utf-8")
    return ziel


def test_unbekanntes_merkmal_wird_gemeldet(tmp_path):
    pfad = _abgewandelt(tmp_path, "<FEATURE><FNAME>EF001792</FNAME>",
                        "<FEATURE><FNAME>EF001625</FNAME><FVALUE>PVC</FVALUE></FEATURE><FEATURE><FNAME>EF001792</FNAME>")
    erg = bmecat.lesen(pfad)
    assert erg.nicht_abgebildet == ["MK-NYMJ-3X15: ETIM-11.0 EF001625"] and erg.abgebildet == 99


def test_fehlende_pflichtangabe_verhindert_den_pass(tmp_path):
    pfad = _abgewandelt(tmp_path, "<FEATURE><FNAME>LE_NUMMER</FNAME><FVALUE>LE-2026-0101</FVALUE></FEATURE>", "")
    erg = bmecat.lesen(pfad)
    assert len(erg.artikel) == 4 and erg.fehler == ["MK-NYMJ-3X15: Pflichtangaben fehlen: dop_nummer"]


def test_falscher_wert_wird_gemeldet(tmp_path):
    pfad = _abgewandelt(tmp_path, "<FNAME>EF016498</FNAME><FVALUE>false</FVALUE>",
                        "<FNAME>EF016498</FNAME><FVALUE>vielleicht</FVALUE>")
    assert bmecat.lesen(pfad).fehler == ["MK-NYMJ-3X15: halogenfrei: kein Wahrheitswert: 'vielleicht'"]


def test_ohne_namensraum_gleich(tmp_path):
    pfad = _abgewandelt(tmp_path, ' xmlns="http://www.bmecat.org/bmecat/2005"', "")
    assert bmecat.lesen(pfad).artikel == bmecat.lesen(KATALOG).artikel


def test_kein_bmecat(tmp_path):
    (tmp_path / "x.xml").write_text("<katalog/>")
    with pytest.raises(bmecat.KatalogFehler):
        bmecat.lesen(tmp_path / "x.xml")


@pytest.mark.skipif(not Path(ONTOLOGIEN).exists(), reason="Construct-X-Ontologien fehlen (bau/upstream-bauen.sh)")
def test_gewandelt_und_geprueft_wie_aus_der_datenbank():
    bericht, paesse = bmecat.wandeln(KATALOG, ONTOLOGIEN)
    assert bericht["gewandelt"] == 5 and all(p["teilmodelle"] == 4 for p in bericht["paesse"])
    gesperrt = [p for p in bericht["paesse"] if not p["freigegeben"]]
    assert [p["artikelnummer"] for p in gesperrt] == ["MK-NYMJ-5X25"]
    assert all(p.turtle for p in paesse)
