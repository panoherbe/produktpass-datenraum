"""Gaia-X-Selbstbeschreibung des Produktpass-Angebots (Teilnehmer, Dienstangebot, virtuelle Ressource).

Erzeugt JSON-LD im Gaia-X-Vokabular (gx, Ontologie 2.5.0) und prüft es gegen die offiziellen Gaia-X-SHACL-Formen
(npm-Paket @gaia-x/ontology, von bau/upstream-bauen.sh geholt). Ehrlich: Die Form ist geprüft, eine Bestätigung
durch einen Gaia-X Digital Clearing House (Compliance-Dienst mit echtem Zertifikat) gibt es hier nicht.

    python -m wandler.gaiax --gaiax upstream/gaia-x-ontology/package --ausgabe nachweis/<datum>
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from rdflib import Graph
from rdflib.namespace import RDFS, SH

GX = "https://w3id.org/gaia-x/development#"
KONTEXT = {"gx": GX, "schema": "https://schema.org/", "dcterms": "http://purl.org/dc/terms/", "vcard": "http://www.w3.org/2006/vcard/ns#",
           "xsd": "http://www.w3.org/2001/XMLSchema#", "ex": "https://hersteller.example/gaia-x/"}
AGB_TEXT = "Nutzungsbedingungen Produktpass-Dienst (Beispiel). Nur für Mitglieder des Datenraums.".encode()


def selbstbeschreibung(dienst_url: str = "http://produktpass-dienst:8000",
                       dsp_url: str = "http://provider-controlplane:9020/dsp/2025-1") -> dict:
    # Jeder Knoten mit eigener Kennung (keine leeren Knoten): der Katalog legt die Beschreibung als Tripel ab und
    # nimmt leere Knoten dabei nicht an (gesehen am 10.12.2026, registry 922a952).
    anschrift = {"@id": "ex:anschrift", "@type": "gx:Address", "vcard:street-address": "Kupferweg 7",
                 "vcard:locality": "Musterstadt", "vcard:postal-code": "59000", "gx:countryCode": "DE",
                 "gx:countryName": "Deutschland"}
    return {"@context": KONTEXT, "@graph": [
        {"@id": "ex:hersteller", "@type": "gx:LegalPerson", "schema:name": "Musterkabelwerk GmbH (Beispiel)",
         "gx:registrationNumber": {"@id": "ex:registernummer"},
         "gx:legalAddress": {"@id": "ex:anschrift"}, "gx:headquartersAddress": {"@id": "ex:anschrift"}},
        anschrift,
        {"@id": "ex:registernummer", "@type": "gx:LocalRegistrationNumber", "gx:local": "HRB 00000 (Beispiel)"},
        {"@id": "ex:agb", "@type": "gx:TermsAndConditions", "gx:url": {"@id": f"{dienst_url}/agb"},
         "gx:hash": hashlib.sha256(AGB_TEXT).hexdigest()},
        {"@id": "ex:export", "@type": "gx:DataAccountExport", "gx:requestType": "API", "gx:accessType": "digital",
         "gx:formatType": "application/json"},
        {"@id": "ex:produktpass-dienst", "@type": "gx:ServiceOffering",
         "schema:name": "Digitaler Produktpass für Kabel (Bauprodukte)",
         "schema:description": "Verwaltungsschalen nach IDTA 02099-1, 02006-3-0, 02023-1-0 mit Leistungserklärung; "
                               "Abruf über einen Construct-X-Konnektor (DSP), nur für Mitglieder mit passender Rolle.",
         "gx:keyword": ["Digitaler Produktpass", "Asset Administration Shell", "Bauprodukt", "EN 50575"],
         "gx:providedBy": {"@id": "ex:hersteller"},
         "gx:serviceOfferingTermsAndConditions": {"@id": "ex:agb"},
         "gx:dataProtectionRegime": "GDPR2016",
         "gx:dataAccountExport": {"@id": "ex:export"},
         "gx:servicePolicy": {"@id": "ex:richtlinie"},
         "gx:aggregationOfResources": {"@id": "ex:produktpaesse"},
         "gx:endpoint": {"@id": "ex:dsp-endpunkt"}},
        {"@id": "ex:richtlinie", "@type": "gx:AccessUsagePolicy", "gx:policyLanguage": "ODRL",
         "gx:policyDocument": "Zugang und Vertrag nur mit MembershipCredential, Rolle Elektrofachbetrieb oder Planer"},
        {"@id": "ex:dsp-endpunkt", "@type": "gx:Endpoint", "gx:endpointURL": {"@id": dsp_url},
         "gx:standardConformity": {"@id": "ex:dsp"}},
        {"@id": "ex:dsp", "@type": "gx:StandardConformity", "dcterms:title": "Dataspace Protocol 2025-1",
         "gx:standardReference": {"@id": "https://eclipse-dataspace-protocol-base.github.io/DataspaceProtocol/2025-1/"}},
        {"@id": "ex:produktpaesse", "@type": "gx:VirtualResource", "schema:name": "Produktpässe Kabel",
         "gx:copyrightOwnedBy": {"@id": "ex:hersteller"}, "gx:license": "CC-BY-4.0",
         "gx:resourcePolicy": "Zugang nur für Mitglieder des Datenraums (MembershipCredential), Vertrag nur für Elektrofachbetriebe und Planer"},
    ]}


def pruefen(jsonld: dict, gaiax: Path) -> tuple[bool, list[str]]:
    from pyshacl import validate

    daten = Graph().parse(data=json.dumps(jsonld), format="json-ld")
    formen = Graph().parse(gaiax / "shapes" / "shapes.shacl.ttl")
    ontologie = Graph()
    for datei in sorted((gaiax / "ontology").glob("*.ttl")):
        ontologie.parse(datei)
    for t in ontologie.triples((None, RDFS.subClassOf, None)):
        daten.add(t)
    konform, ergebnis, _ = validate(daten, shacl_graph=formen, inference="none", allow_warnings=True)
    meldungen = sorted({f"{ergebnis.value(r, SH.focusNode)} {ergebnis.value(r, SH.resultPath)}: "
                        f"{ergebnis.value(r, SH.resultMessage)}"
                        for r in ergebnis.subjects(SH.resultSeverity, SH.Violation)})
    return bool(konform) and not meldungen, meldungen


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--gaiax", type=Path, required=True)
    p.add_argument("--ausgabe", type=Path, required=True)
    a = p.parse_args(argv)
    sd = selbstbeschreibung()
    ok, meldungen = pruefen(sd, a.gaiax)
    a.ausgabe.mkdir(parents=True, exist_ok=True)
    (a.ausgabe / "gaia-x-selbstbeschreibung.jsonld").write_text(json.dumps(sd, ensure_ascii=False, indent=2))
    (a.ausgabe / "gaia-x-pruefung.json").write_text(json.dumps(
        {"konform": ok, "formen": "@gaia-x/ontology 2.5.0 shapes/shapes.shacl.ttl", "meldungen": meldungen},
        ensure_ascii=False, indent=2))
    print("konform" if ok else f"{len(meldungen)} Meldungen:\n" + "\n".join(meldungen))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
