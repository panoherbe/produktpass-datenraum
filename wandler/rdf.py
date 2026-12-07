"""Den Produktpass als RDF beschreiben, mit den Kernontologien von Construct-X.

Hersteller (conx-org), Anschrift (conx-addr mit Referenzdaten für Land und Bundesland), Leistungserklärung als
Dokument (conx-doc, Dokumenttyp „Nachweisdokument“, Status „ausgestellt“), Kennungen (adms:Identifier) und
Produkteigenschaften mit Einheit (conx-vso, QUDT). Was Construct-X (noch) nicht abdeckt, steht im eigenen
Namensraum pp: (Bauprodukt, Brandverhalten, GTIN als Kennungssystem) und ist dort als Entwurf gekennzeichnet.
"""
from __future__ import annotations

from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, SKOS, XSD

from .aas import BASIS, NS, produktkennung
from .quelle import Artikel, Hersteller

ADDR = Namespace("https://w3id.org/constructx/address#")
ORG = Namespace("https://w3id.org/constructx/organization#")
DOC = Namespace("https://w3id.org/constructx/document#")
VSO = Namespace("https://w3id.org/constructx/vso#")
ADMS = Namespace("http://www.w3.org/ns/adms#")
SCHEMA = Namespace("https://schema.org/")
QUDT = Namespace("http://qudt.org/schema/qudt/")
UNIT = Namespace("http://qudt.org/vocab/unit/")
PP = Namespace(f"{NS}/ns#")
COUNTRY = Namespace("https://www.construct-x.org/vocab/country#")
AREA = Namespace("https://www.construct-x.org/vocab/administrative-area/iso-3166-2-de#")
ROLE = Namespace("https://www.construct-x.org/vocab/address-role#")
DOCTYPE = Namespace("https://www.construct-x.org/vocab/document-type#")
DOCSTATUS = Namespace("https://www.construct-x.org/vocab/document-status#")

REFERENZDATEN = [
    "datasets/reference/administrative-territories/iso-3166-1-countries/data/countries.ttl",
    "datasets/reference/administrative-territories/iso-3166-2-de/data/administrative-areas.ttl",
    "datasets/reference/vocabularies/address-roles/address-roles.ttl",
    "datasets/reference/vocabularies/document-type/document-type.ttl",
    "datasets/reference/vocabularies/document-status/document-status.ttl",
    "datasets/reference/vocabularies/identifier-scheme/identifier-scheme.ttl",
]
MODULE = ["address", "agent", "contact", "document", "identifier", "organization", "vso"]


def binden(g: Graph) -> Graph:
    for p, ns in (("conx-addr", ADDR), ("conx-org", ORG), ("conx-doc", DOC), ("conx-vso", VSO), ("adms", ADMS),
                  ("schema", SCHEMA), ("qudt", QUDT), ("unit", UNIT), ("pp", PP), ("countries", COUNTRY),
                  ("areas", AREA), ("roles", ROLE), ("document-type", DOCTYPE), ("document-status", DOCSTATUS),
                  ("skos", SKOS)):
        g.bind(p, ns)
    return g


@lru_cache(maxsize=4)
def ontologien(wurzel: str) -> Graph:
    """Kernontologien und Referenzdaten von Construct-X (für die Prüfung mit in den Datengraphen gemischt)."""
    w = Path(wurzel)
    g = Graph()
    for m in MODULE:
        for datei in sorted((w / "modules/core" / m / "ontology").glob("*.ttl")):
            g.parse(datei)
    for rel in REFERENZDATEN:
        g.parse(w / rel)
    return g


@lru_cache(maxsize=4)
def formen(wurzel: str, eigene: str) -> Graph:
    """SHACL-Regeln: Construct-X-Kernregeln plus die eigenen Regeln für Bauprodukte (formen/produktpass.ttl)."""
    g = Graph()
    for m in MODULE:
        datei = Path(wurzel) / "modules/core" / m / "shapes" / "core.ttl"
        if datei.exists():
            g.parse(datei)
    g.parse(eigene)
    return g


def _eigenschaft(g: Graph, traeger: URIRef, name: str, wert, einheit: URIRef | None = None) -> None:
    zuweisung = URIRef(f"{traeger}#eigenschaft-{name}")
    zustand = URIRef(f"{traeger}#zustand-{name}")
    g.add((traeger, VSO.hasProperty, zuweisung))
    g.add((zuweisung, RDF.type, VSO.AssignedProperty))
    g.add((zuweisung, VSO.hasPropertyReference, PP[f"eigenschaft-{name}"]))
    g.add((zuweisung, VSO.hasPropertyState, zustand))
    g.add((zustand, RDF.type, VSO.PropertyState))
    typ = XSD.decimal if isinstance(wert, (Decimal, float)) else XSD.integer if isinstance(wert, int) else None
    g.add((zustand, SCHEMA.value, Literal(str(wert), datatype=typ) if typ else Literal(str(wert))))
    if einheit is not None:
        g.add((zustand, VSO.hasUsedUnit, einheit))
        g.add((einheit, RDF.type, QUDT.Unit))


def graph(a: Artikel, h: Hersteller) -> Graph:
    g = binden(Graph())
    org = URIRef(f"{h.web}/#organisation")
    anschrift = URIRef(f"{h.web}/#anschrift")
    zuordnung = URIRef(f"{h.web}/#anschrift-zuordnung")
    g.add((org, RDF.type, ORG.Organization))
    g.add((org, ORG.name, Literal(h.name, lang="de")))
    g.add((org, ADDR.hasLocationAssignment, zuordnung))
    g.add((zuordnung, RDF.type, ADDR.LocationAssignment))
    g.add((zuordnung, ADDR.hasAssignedAddress, anschrift))
    g.add((zuordnung, ADDR.hasLocationRole, ROLE.PostalAddressRole))
    g.add((anschrift, RDF.type, ADDR.Address))
    g.add((anschrift, ADDR.streetName, Literal(h.strasse, lang="de")))
    g.add((anschrift, ADDR.houseNumber, Literal(h.hausnummer)))
    g.add((anschrift, ADDR.postalCode, Literal(h.plz)))
    g.add((anschrift, ADDR.localityName, Literal(h.ort, lang="de")))
    g.add((anschrift, ADDR.hasCountry, COUNTRY[h.land]))
    g.add((anschrift, ADDR.hasAdministrativeArea, AREA[h.bundesland]))

    produkt = URIRef(produktkennung(a))
    g.add((produkt, RDF.type, PP.Bauprodukt))
    g.add((produkt, RDFS.label, Literal(a.bezeichnung, lang="de")))
    g.add((produkt, PP.hersteller, org))
    g.add((produkt, PP.verwaltungsschale, URIRef(f"{BASIS}/aas/{a.gtin14}")))
    kennung = BNode()
    g.add((produkt, ADMS.identifier, kennung))
    g.add((kennung, RDF.type, ADMS.Identifier))
    g.add((kennung, SKOS.notation, Literal(a.gtin, datatype=PP.gtin)))
    g.add((kennung, ADMS.schemaAgency, Literal("GS1")))

    _eigenschaft(g, produkt, "aderzahl", int(a.aderzahl))
    _eigenschaft(g, produkt, "nennquerschnitt", a.querschnitt_mm2, UNIT.MilliM2)
    _eigenschaft(g, produkt, "aussendurchmesser", a.aussendurchmesser_mm, UNIT.MilliM)
    _eigenschaft(g, produkt, "gewicht", a.gewicht_kg_km, UNIT["KiloGM-PER-KiloM"])
    _eigenschaft(g, produkt, "nennspannung", a.nennspannung)
    _eigenschaft(g, produkt, "co2-fussabdruck-ring-100m-a1-a3", a.pcf_kg_co2e_100m, UNIT.KiloGM)

    le = URIRef(f"{h.web}/leistungserklaerung/{a.dop_nummer}")
    g.add((produkt, PP.leistungserklaerung, le))
    g.add((le, RDF.type, DOC.Document))
    g.add((le, RDF.type, PP.Leistungserklaerung))
    g.add((le, DOC.title, Literal(f"Leistungserklärung Nr. {a.dop_nummer} – {a.typ} {a.bezeichnung}", lang="de")))
    g.add((le, DOC.documentType, DOCTYPE.evidenceDocument))
    g.add((le, DOC.documentStatus, DOCSTATUS.issued))
    g.add((le, DOC.issued, Literal(a.dop_datum.isoformat(), datatype=XSD.date)))
    nummer = BNode()
    g.add((le, ADMS.identifier, nummer))
    g.add((nummer, RDF.type, ADMS.Identifier))
    g.add((nummer, SKOS.notation, Literal(a.dop_nummer, datatype=PP.leistungserklaerungsnummer)))
    g.add((le, PP.harmonisierteNorm, Literal(a.norm)))
    g.add((le, PP.bewertungssystem, Literal(a.avcp)))
    g.add((le, PP.brandverhaltensklasse, Literal(a.brandklasse)))
    for pfad, wert in ((PP.rauchentwicklung, a.rauch), (PP.brennendesAbtropfen, a.tropfen), (PP.aciditaet, a.aciditaet)):
        if wert:
            g.add((le, pfad, Literal(wert)))
    g.add((le, PP.gesamtklasse, Literal(a.brandverhalten)))
    if a.notifizierte_stelle:
        g.add((le, PP.notifizierteStelle, Literal(a.notifizierte_stelle)))
    return g
