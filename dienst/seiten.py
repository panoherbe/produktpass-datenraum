"""Einfache HTML-Seiten für Hersteller und Rundgang (keine Abhängigkeiten, große Schrift, wenige Elemente)."""
from __future__ import annotations

from html import escape

STIL = """
:root{--akzent:#0b5866;--gruen:#1f7a3a;--rot:#b42318;--grau:#5b6770;--hell:#f3f6f7;--rand:#d9e1e4}
*{box-sizing:border-box}body{margin:0;font:17px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1b2429;background:#fff}
header{background:var(--akzent);color:#fff;padding:22px 32px}header h1{margin:0;font-size:26px}header p{margin:4px 0 0;opacity:.9}
main{max-width:1080px;margin:0 auto;padding:24px 32px 48px}
.hinweis{background:#fff8e1;border:1px solid #f0d58a;padding:10px 14px;border-radius:8px;font-size:15px;margin:0 0 20px}
.kacheln{display:flex;gap:14px;flex-wrap:wrap;margin:0 0 22px}.kachel{flex:1;min-width:170px;background:var(--hell);border-radius:10px;padding:14px 16px}
.kachel b{display:block;font-size:30px;color:var(--akzent)}table{width:100%;border-collapse:collapse;font-size:16px}
th{text-align:left;background:var(--akzent);color:#fff;padding:9px 10px;font-weight:600}td{padding:10px;border-bottom:1px solid var(--rand);vertical-align:top}
tr:nth-child(even) td{background:#fafcfc}.ok{color:var(--gruen);font-weight:600}.nein{color:var(--rot);font-weight:600}
.marke{display:inline-block;padding:3px 10px;border-radius:999px;font-size:14px;font-weight:600;white-space:nowrap}
.marke.ok{background:#e3f4e8}.marke.nein{background:#fde7e5}.klein{font-size:14px;color:var(--grau)}
a{color:var(--akzent)}h2{font-size:21px;margin:28px 0 10px}.gross{font-size:34px;font-weight:700;color:var(--akzent)}
dl{display:grid;grid-template-columns:240px 1fr;gap:6px 16px;margin:0}dt{color:var(--grau)}dd{margin:0}
code{background:var(--hell);padding:1px 5px;border-radius:4px;font-size:14px}
table.eng td{padding:6px 10px;font-size:15px;line-height:1.35}table.eng th{padding:7px 10px}table.eng .marke{padding:1px 9px}
"""


QUELLEN = {"db": "Bestandsdatenbank (MariaDB)",
           "rest": "REST-Adapter der Bestandsplattform (PHP), nur lesend auf der Bestandsdatenbank (MariaDB)"}


def _seite(titel: str, untertitel: str, inhalt: str) -> str:
    return (f"<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width,initial-scale=1'><title>{escape(titel)}</title><style>{STIL}</style>"
            f"</head><body><header><h1>{escape(titel)}</h1><p>{escape(untertitel)}</p></header><main>"
            f"<p class='hinweis'>Alle Hersteller- und Produktdaten hier sind <b>erfundene Beispieldaten</b>.</p>"
            f"{inhalt}</main></body></html>")


def _zahl(wert, stellen: int | None = None) -> str:
    """Zahl mit deutschem Komma: 2.50 → '2,5', mit stellen=1: 14.2 → '14,2'."""
    text = f"{wert:.{stellen}f}" if stellen is not None else f"{wert:g}"
    return text.replace(".", ",")


def _marke(ok: bool, ja: str = "bestanden", nein: str = "nicht bestanden") -> str:
    return f"<span class='marke {'ok' if ok else 'nein'}'>{'✓ ' + ja if ok else '✗ ' + nein}</span>"


def uebersicht(stand: dict, herkunft: dict | None = None) -> str:
    paesse = stand["paesse"]
    if not paesse:
        return _seite("Produktpässe des Herstellers", "lädt …",
                      f"<p>Die Bestandsplattform wird gelesen … {escape(stand.get('fehler') or '')}</p>")
    frei = sum(p.freigegeben for p in paesse)
    zeilen = []
    for p in paesse:
        a = p.artikel
        erster = next((m for b in p.befunde if not b.bestanden for m in b.meldungen), "")
        status = ("<span class='ok'>im Datenraum angeboten</span>" if p.freigegeben else
                  f"<span class='nein'>gesperrt</span><div class='klein'>{escape(erster)}</div>")
        zeilen.append(f"<tr><td><a href='/pass/{p.id}'><b>{escape(a.bezeichnung)}</b></a><div class='klein'>"
                      f"{escape(a.artikelnummer)} · GTIN {escape(a.gtin)}</div></td><td>{escape(a.brandverhalten)}</td>"
                      f"<td>{''.join(_marke(b.bestanden, '', '') + ' ' for b in p.befunde)}</td><td>{status}</td></tr>")
    inhalt = (f"<div class='kacheln'><div class='kachel'><b>{len(paesse)}</b>Artikel gelesen</div>"
              f"<div class='kachel'><b>{frei}</b>Pässe geprüft und angeboten</div>"
              f"<div class='kachel'><b>{len(paesse) - frei}</b>gesperrt (Prüfung nicht bestanden)</div>"
              f"<div class='kachel'><b>{str(stand['sekunden']).replace('.', ',')} s</b>lesen, wandeln, prüfen</div></div>"
              "<table><tr><th>Produkt</th><th>Brandverhalten</th><th>Prüfungen (GTIN · IDTA-Pflichtangaben · "
              "AAS-Metamodell · SHACL)</th><th>Status</th></tr>" + "".join(zeilen) + "</table>"
              f"<p class='klein'>Quelle: {QUELLEN.get((herkunft or {}).get('quelle'), 'Bestandsdatenbank (MariaDB)')}. "
              "Gewandelt in Verwaltungsschalen nach IDTA "
              "02099-1, 02006-3-0, 02023-1-0 und RDF nach den Construct-X-Kernontologien. "
              "<a href='/api/docs'>Schnittstelle</a> · <a href='/ablauf'>letzter Ablauf im Datenraum</a></p>")
    return _seite("Produktpässe des Herstellers", "aus der Bestandsplattform gewandelt, geprüft, im Datenraum "
                  "angeboten", inhalt)


def pass_seite(p) -> str:
    a, h = p.artikel, p.hersteller
    befunde = "".join(
        f"<tr><td>{escape(b.pruefung)}</td><td>{_marke(b.bestanden)}</td><td class='klein'>"
        f"{'<br>'.join(escape(m) for m in b.meldungen) or '–'}</td></tr>" for b in p.befunde)
    teilmodelle = "".join(
        f"<tr><td><b>{escape(sm['idShort'])}</b></td><td class='klein'><code>{escape(sm['semanticId']['keys'][0]['value'])}"
        f"</code></td><td><a href='/aas/{p.id}/submodels/{escape(sm['idShort'])}'>JSON</a></td></tr>"
        for sm in p.umgebung["submodels"]) if p.freigegeben else ""
    inhalt = (
        f"<div class='kacheln'><div class='kachel'>Brandverhalten<div class='gross'>{escape(a.brandverhalten)}</div>"
        f"EN 13501-6</div><div class='kachel'>CO₂-Fußabdruck A1–A3<div class='gross'>{_zahl(a.pcf_kg_co2e_100m, 1)} kg</div>"
        f"je Ring zu 100 m (erfunden)</div><div class='kachel'>Status<div class='gross'>"
        f"{'frei' if p.freigegeben else 'gesperrt'}</div>{'im Datenraum angeboten' if p.freigegeben else 'Prüfung nicht bestanden'}"
        f"</div></div><h2>Auf einen Blick</h2><dl>"
        f"<dt>Hersteller</dt><dd>{escape(h.name)}, {escape(h.strasse)} {escape(h.hausnummer)}, {escape(h.plz)} {escape(h.ort)}</dd>"
        f"<dt>Produkt</dt><dd>{escape(a.typ)} · {escape(a.bezeichnung)}</dd>"
        f"<dt>GTIN · Artikelnummer</dt><dd>{escape(a.gtin)} · {escape(a.artikelnummer)}</dd>"
        f"<dt>Leistungserklärung</dt><dd>Nr. {escape(a.dop_nummer)} vom {a.dop_datum:%d.%m.%Y}, {escape(a.norm)}, "
        f"Bewertungssystem {escape(a.avcp)}</dd><dt>Verwendungszweck</dt><dd>{escape(a.verwendungszweck)}</dd>"
        f"<dt>Aufbau</dt><dd>{a.aderzahl} × {_zahl(a.querschnitt_mm2)} mm², {escape(a.nennspannung)}, {escape(a.leiter)}, "
        f"{'halogenfrei' if a.halogenfrei else 'nicht halogenfrei'}</dd></dl>"
        f"<h2>Prüfungen</h2><table><tr><th>Prüfung</th><th>Ergebnis</th><th>Meldungen</th></tr>{befunde}</table>"
        + (f"<h2>Verwaltungsschale</h2><table><tr><th>Teilmodell</th><th>Semantik</th><th></th></tr>{teilmodelle}</table>"
           f"<p class='klein'>Ganz: <a href='/aas/{p.id}'>AAS-Umgebung (JSON)</a> · <a href='/aas/{p.id}/rdf'>RDF (Turtle)</a></p>"
           if p.freigegeben else ""))
    return _seite(f"Produktpass: {a.bezeichnung}", f"{h.name} · gewandelt in {p.millisekunden:.0f} ms", inhalt)


def ablauf_seite(bericht: dict | None, gaia_x: dict | None = None) -> str:
    if not bericht:
        return _seite("Ablauf im Datenraum", "noch kein Lauf", "<p>Noch kein Ablauf gemessen.</p>")
    schritte = "".join(f"<tr><td>{escape(s['schritt'])}</td><td>{_marke(s['ok'], 'ok', 'Fehler')}</td>"
                       f"<td>{s['sekunden']:.2f} s</td></tr>" for s in bericht["schritte"])
    pruef = "".join(f"<tr><td>{escape(x['pruefung'])}</td><td>{_marke(x['bestanden'])}</td></tr>"
                    for x in bericht["pruefungen"])
    erhalten = "".join(f"<tr><td>{escape(x['asset'])}</td><td>{x['bytes']:,} Byte".replace(",", ".") +
                       f"</td><td><code>{escape(x['sha256'][:16])}…</code></td></tr>" for x in bericht.get("abgerufen", []))
    gx = ""
    if gaia_x is not None:
        gx = (f"<div class='kachel'><b>{len(gaia_x['meldungen'])}</b>Meldungen der Gaia-X-Prüfung"
              f"<div class='klein'>{escape(gaia_x['formen'])}</div></div>")
    inhalt = (f"<div class='kacheln'><div class='kachel'><b>{sum(x['bestanden'] for x in bericht['pruefungen'])} von "
              f"{len(bericht['pruefungen'])}</b>Prüfungen bestanden</div>"
              f"<div class='kachel'><b>{len(bericht.get('abgerufen', []))}</b>Pässe per Vertrag abgerufen</div>"
              f"<div class='kachel'><b>{str(bericht['gesamt_sekunden']).replace('.', ',')} s</b>ganzer Ablauf, "
              f"{len(bericht['schritte'])} Schritte</div>{gx}</div>"
              f"<h2>Prüfungen</h2><table class='eng'><tr><th>Prüfung</th><th>Ergebnis</th></tr>{pruef}</table>"
              f"<h2>Beim Elektrobetrieb angekommen</h2><table><tr><th>Datenangebot</th><th>Größe</th><th>SHA-256</th></tr>"
              f"{erhalten}</table>"
              f"<h2>Schritte</h2><table><tr><th>Schritt</th><th></th><th>Dauer</th></tr>{schritte}</table>"
              f"<p class='klein'>Gemessen {escape(bericht['erzeugt'])} (UTC).</p>")
    return _seite("Ablauf im Datenraum", "Aussteller → Hersteller → Elektrobetrieb über die Construct-X-Konnektoren",
                  inhalt)
