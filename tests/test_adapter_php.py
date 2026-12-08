"""PHP-Adapter gegen die echte Bestandsdatenbank (MariaDB mit daten/bestand.sql). Läuft mit
adapter-php/gegen-datenbank.sh (CI und lokal); ohne dessen Umgebung übersprungen."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from urllib.parse import unquote, urlparse

import pytest

from wandler import quelle

ADAPTER, DSN, LESE_DSN = (os.environ.get(k) for k in ("ADAPTER_URL", "BESTAND_DSN", "LESE_DSN"))
pytestmark = pytest.mark.skipif(not (ADAPTER and DSN and LESE_DSN), reason="nur mit adapter-php/gegen-datenbank.sh")


def test_adapter_liefert_feld_fuer_feld_dieselben_stammdaten_wie_die_datenbank():
    v = quelle.vergleichen(quelle.lesen(DSN), quelle.lesen_rest(ADAPTER))
    assert v["abweichungen"] == [] and v["artikel"] == 5 and v["hersteller"] == 1, v
    assert v["felder"] == 5 * 27 + 9


def test_ein_artikel_und_eine_unbekannte_nummer():
    with urllib.request.urlopen(f"{ADAPTER}/api/artikel/MK-NHXMH-3X25") as antwort:
        artikel = json.load(antwort)
    assert artikel["brandklasse"] == "Cca" and artikel["hersteller"]["id"] == 1
    with pytest.raises(urllib.error.HTTPError) as fehler:
        urllib.request.urlopen(f"{ADAPTER}/api/artikel/MK-GIBT-ES-NICHT")
    assert fehler.value.code == 404


def test_nur_lesend_ueber_http_und_in_der_datenbank():
    with pytest.raises(urllib.error.HTTPError) as fehler:
        urllib.request.urlopen(urllib.request.Request(f"{ADAPTER}/api/artikel", data=b"{}", method="POST"))
    assert fehler.value.code == 405
    import pymysql

    u = urlparse(LESE_DSN)
    with pymysql.connect(host=u.hostname, port=u.port or 3306, user=unquote(u.username), password=unquote(u.password),
                         database=u.path.lstrip("/")) as verbindung, verbindung.cursor() as c:
        c.execute("SELECT COUNT(*) FROM artikel")
        assert c.fetchone()[0] == 5
        with pytest.raises(pymysql.err.MySQLError) as verweigert:
            c.execute("UPDATE artikel SET baujahr = 2000")
        assert verweigert.value.args[0] == 1142  # Befehl für diesen Benutzer verweigert
