"""Tests ohne Datenbank: Wandeln und Prüfen zweier Beispielartikel (einer gültig, einer mit eingespieltem Fehler)."""
from __future__ import annotations

import os
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from wandler import aas, paesse, quelle, vorlagen

ONTOLOGIEN = os.environ.get("ONTOLOGIEN", str(Path(__file__).resolve().parents[1] / "upstream/constructx-ontologies"))
pytestmark = pytest.mark.skipif(not Path(ONTOLOGIEN).exists(), reason="Construct-X-Ontologien fehlen (bau/upstream-bauen.sh)")

HERSTELLER = quelle.Hersteller(1, "Musterkabelwerk GmbH (Beispiel)", "Kupferweg", "7", "59000", "Musterstadt", "DEU",
                               "DE-NW", "https://hersteller.example")
GUT = quelle.Artikel(
    "MK-NHXMH-3X25", "4012345000023", "NHXMH-J 3x2,5 mm²", "Halogenfreie Mantelleitungen", "NHXMH-J",
    "EN 50575:2014+A1:2016", "Stromversorgung in Gebäuden", "Cca", "s1", "d1", "a1", "1+", "0000", "LE-2026-0102",
    date(2026, 3, 2), 3, Decimal("2.50"), "300/500 V", "Cu", True, Decimal("10.20"), Decimal("175.0"),
    Decimal("21.900"), "DE", 2026, datetime(2026, 11, 20, 9, 12), 1)


def test_gtin_pruefziffer():
    assert quelle.gtin_gueltig("4012345000016")
    assert quelle.gtin_gueltig("4012345000054")
    assert not quelle.gtin_gueltig("4012345000017")


def test_brandverhalten_als_text():
    assert GUT.brandverhalten == "Cca-s1,d1,a1"
    assert replace(GUT, brandklasse="Eca", rauch=None, tropfen=None, aciditaet=None).brandverhalten == "Eca"


def test_gueltiger_artikel_wird_freigegeben():
    p = paesse.wandeln(GUT, HERSTELLER, ONTOLOGIEN)
    fehler = {b.pruefung: b.meldungen for b in p.befunde if not b.bestanden}
    assert p.freigegeben, fehler
    namen = [sm["idShort"] for sm in p.umgebung["submodels"]]
    assert namen == ["DppMetadata", "Nameplate", "CarbonFootprint", "Leistungserklaerung"]


def test_semantik_kommt_aus_den_idta_vorlagen():
    umgebung, luecken = aas.umgebung(GUT, HERSTELLER)
    assert not any(luecken.values()), luecken
    typenschild = next(sm for sm in umgebung["submodels"] if sm["idShort"] == "Nameplate")
    assert typenschild["semanticId"]["keys"][0]["value"] == "https://admin-shell.io/idta/nameplate/3/0/Nameplate"
    vorlage = vorlagen.submodell(aas.DATEIEN["typenschild"])["submodelElements"]
    for el in typenschild["submodelElements"]:
        quelle_el = next(v for v in vorlage if v["idShort"] == el["idShort"])
        assert el["semanticId"] == quelle_el["semanticId"], el["idShort"]


@pytest.mark.parametrize("aenderung, regel", [
    ({"brandklasse": "Eca", "rauch": "s1", "tropfen": None, "aciditaet": None, "avcp": "3"}, "PP-020"),
    ({"aciditaet": None}, "PP-021"),
    ({"avcp": "3"}, "PP-022"),
    ({"brandklasse": "Xca"}, "PP-011"),
])
def test_eingespielte_fehler_werden_gefunden(aenderung, regel):
    p = paesse.wandeln(replace(GUT, **aenderung), HERSTELLER, ONTOLOGIEN)
    assert not p.freigegeben
    meldungen = [m for b in p.befunde for m in b.meldungen]
    assert any(regel in m for m in meldungen), meldungen


def test_falsche_gtin_sperrt():
    p = paesse.wandeln(replace(GUT, gtin="4012345000024"), HERSTELLER, ONTOLOGIEN)
    assert not p.freigegeben
