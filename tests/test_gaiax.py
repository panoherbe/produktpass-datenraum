"""Die Gaia-X-Selbstbeschreibung besteht die offiziellen Gaia-X-SHACL-Formen (Ontologie 2.5.0)."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from wandler import gaiax

GAIAX = Path(os.environ.get("GAIAX", Path(__file__).resolve().parents[1] / "upstream/gaia-x-ontology/package"))
pytestmark = pytest.mark.skipif(not (GAIAX / "shapes").exists(), reason="Gaia-X-Formen fehlen (bau/upstream-bauen.sh)")


def test_selbstbeschreibung_ist_konform():
    ok, meldungen = gaiax.pruefen(gaiax.selbstbeschreibung(), GAIAX)
    assert ok, meldungen


def test_fehlender_anbieter_wird_gemeldet():
    sd = gaiax.selbstbeschreibung()
    angebot = next(k for k in sd["@graph"] if k["@id"] == "ex:produktpass-dienst")
    del angebot["gx:providedBy"]
    ok, meldungen = gaiax.pruefen(sd, GAIAX)
    assert not ok and any("providedBy" in m for m in meldungen), meldungen
