"""Prüfungen eines Produktpasses: AAS-Metamodell, Pflichtangaben der IDTA-Vorlagen, SHACL, GTIN-Prüfziffer.

Nur ein Pass, der alle Prüfungen besteht, wird im Datenraum angeboten (Freigabe).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import RDFS, SH

from . import rdf
from .quelle import Artikel, gtin_gueltig

FORMEN = Path(__file__).resolve().parent.parent / "formen" / "produktpass.ttl"


@dataclass
class Befund:
    pruefung: str
    bestanden: bool
    meldungen: list[str] = field(default_factory=list)


def aas_metamodell(umgebung: dict) -> Befund:
    """Prüft gegen das AAS-Metamodell V3.0 (aas-core3.0: Struktur und Bedingungen AASd-…)."""
    import aas_core3.jsonization as jsonization
    import aas_core3.verification as verification

    try:
        env = jsonization.environment_from_jsonable(umgebung)
    except jsonization.DeserializationException as e:
        return Befund("AAS-Metamodell V3.0", False, [f"{e.path}: {e.cause}"])
    meldungen = [f"{fehler.path}: {fehler.cause}" for fehler in verification.verify(env)]
    return Befund("AAS-Metamodell V3.0", not meldungen, meldungen)


def pflichtangaben(luecken: dict[str, list[str]]) -> Befund:
    meldungen = [f"{sm}: {p}" for sm, liste in luecken.items() for p in liste]
    return Befund("Pflichtangaben der IDTA-Vorlagen", not meldungen, meldungen)


def gtin(a: Artikel) -> Befund:
    ok = gtin_gueltig(a.gtin)
    return Befund("GTIN-Prüfziffer", ok, [] if ok else [f"GTIN {a.gtin}: Prüfziffer stimmt nicht"])


def mit_referenzen(daten: Graph, ontologie: Graph) -> Graph:
    """Datengraph plus die Referenzdaten, auf die er zeigt (Land, Rolle, Dokumenttyp …), und die Klassenhierarchie.

    So prüfen die Construct-X-Regeln z. B. „Rolle ist eine conx-addr:LocationRole“ gegen das amtliche Vokabular,
    ohne jedes Mal alle Länder der Welt mitzuprüfen.
    """
    g = Graph()
    g += daten
    for o in {o for o in daten.objects() if isinstance(o, URIRef)}:
        for t in ontologie.triples((o, None, None)):
            g.add(t)
    for t in ontologie.triples((None, RDFS.subClassOf, None)):
        g.add(t)
    return g


def shacl(daten: Graph, ontologien: str) -> Befund:
    """Construct-X-Kernregeln (Adresse, Organisation, Dokument, Kennung, Eigenschaften) plus eigene Regeln."""
    from pyshacl import validate

    konform, ergebnis, _ = validate(
        mit_referenzen(daten, rdf.ontologien(ontologien)), shacl_graph=rdf.formen(ontologien, str(FORMEN)),
        inference="none", advanced=True, allow_warnings=True)
    meldungen = []
    for r in ergebnis.subjects(SH.resultSeverity, SH.Violation):
        texte = [str(m) for m in ergebnis.objects(r, SH.resultMessage)]
        deutsch = [t for t in texte if t.startswith("[")] or texte
        fokus = ergebnis.value(r, SH.focusNode)
        meldungen.append(f"{deutsch[0] if deutsch else 'Verstoß'} (bei {fokus})")
    return Befund("SHACL: Construct-X-Kernregeln und Bauprodukt-Regeln", bool(konform) and not meldungen,
                  sorted(set(meldungen)))
