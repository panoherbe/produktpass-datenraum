"""Aus einem Artikel der Bestandsplattform eine Verwaltungsschale (AAS, Metamodell V3.0) mit Produktpass bauen.

Teilmodelle:
  * DppMetadata (IDTA 02099-1, stützt sich auf EN 18223): Kennung des Passes, eindeutige Produktkennung, Status
  * Nameplate (IDTA 02006-3-0): Hersteller, Anschrift, Bezeichnung, Typ, Artikelnummer, Herkunft
  * CarbonFootprint (IDTA 02023-1-0): CO2-Fußabdruck nach EN 15804, Phasen A1-A3 (Werte der Beispieldaten erfunden)
  * Leistungserklaerung (eigener Entwurf, keine IDTA-Vorlage): Angaben der Leistungserklärung nach
    Bauproduktenverordnung für Kabel nach EN 50575 (Brandverhalten nach EN 13501-6, Bewertungssystem)
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from .quelle import Artikel, Hersteller
from .vorlagen import fuellen, kontakt_elemente

BASIS = "https://id.example.org"            # Beispiel-Domain: alle Kennungen hier sind erfunden
NS = "https://produktpass-datenraum.example"  # Namensraum des eigenen Teilmodells
NAMESPACE_UUID = uuid.UUID("6f1c8c2e-3a1d-4a8e-9a63-0f0d2b7d5a11")

DATEIEN = {
    "dpp": "IDTA-02099-1-0-2_DppMetadata.json",
    "typenschild": "IDTA-02006-3-0-3_DigitalNameplate.json",
    "co2": "IDTA-02023-1-0-3_CarbonFootprint.json",
}
LAENDER_ALPHA2 = {"DEU": "DE", "AUT": "AT", "CHE": "CH", "NLD": "NL", "FRA": "FR", "POL": "PL"}


def produktkennung(a: Artikel) -> str:
    """Eindeutige Produktkennung als Web-Link nach dem Muster von GS1 Digital Link (Beispiel-Domain)."""
    return f"{BASIS}/01/{a.gtin14}"


def sm_id(a: Artikel, name: str) -> str:
    return f"{BASIS}/sm/{a.gtin14}/{name}"


def _iso(zeit: datetime) -> str:
    if zeit.tzinfo is None:
        zeit = zeit.replace(tzinfo=timezone.utc)
    return zeit.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _prop(id_short: str, wert, typ: str = "xs:string", semantik: str | None = None) -> dict:
    return {"modelType": "Property", "idShort": id_short, "valueType": typ, "value": str(wert),
            "semanticId": {"type": "ExternalReference",
                           "keys": [{"type": "GlobalReference", "value": semantik or f"{NS}/le/1/0/{id_short}"}]}}


def leistungserklaerung(a: Artikel) -> dict:
    """Eigenes Teilmodell: die Angaben der Leistungserklärung (Declaration of Performance)."""
    brand = [_prop("Klasse", a.brandklasse)]
    for name, wert in (("Rauchentwicklung", a.rauch), ("BrennendesAbtropfen", a.tropfen), ("Aciditaet", a.aciditaet)):
        if wert:
            brand.append(_prop(name, wert))
    brand.append(_prop("Gesamtklasse", a.brandverhalten))
    elemente = [
        _prop("Leistungserklaerungsnummer", a.dop_nummer),
        _prop("Ausstellungsdatum", a.dop_datum.isoformat(), "xs:date"),
        _prop("Produkttyp", f"{a.typ} {a.bezeichnung}"),
        {"modelType": "MultiLanguageProperty", "idShort": "Verwendungszweck",
         "value": [{"language": "de", "text": a.verwendungszweck}],
         "semanticId": {"type": "ExternalReference",
                        "keys": [{"type": "GlobalReference", "value": f"{NS}/le/1/0/Verwendungszweck"}]}},
        _prop("HarmonisierteNorm", a.norm),
        _prop("BewertungssystemAVCP", a.avcp),
        {"modelType": "SubmodelElementCollection", "idShort": "Brandverhalten", "value": brand,
         "semanticId": {"type": "ExternalReference",
                        "keys": [{"type": "GlobalReference", "value": f"{NS}/le/1/0/Brandverhalten"}]}},
    ]
    if a.notifizierte_stelle:
        elemente.append(_prop("NotifizierteStelle", a.notifizierte_stelle))
    return {
        "modelType": "Submodel", "id": sm_id(a, "leistungserklaerung"), "idShort": "Leistungserklaerung",
        "kind": "Instance",
        "description": [{"language": "de", "text": "Angaben der Leistungserklärung nach Bauproduktenverordnung "
                                                    "(eigener Entwurf, keine IDTA-Vorlage)"}],
        "semanticId": {"type": "ExternalReference",
                       "keys": [{"type": "GlobalReference", "value": f"{NS}/le/1/0"}]},
        "submodelElements": elemente,
    }


def umgebung(a: Artikel, h: Hersteller) -> tuple[dict, dict[str, list[str]]]:
    """AAS-Umgebung (assetAdministrationShells, submodels) für einen Artikel und offene Pflichtangaben je Teilmodell."""
    luecken: dict[str, list[str]] = {}
    ids = {k: sm_id(a, k) for k in ("dpp", "typenschild", "co2", "leistungserklaerung")}

    typenschild, luecken["Nameplate"] = fuellen(DATEIEN["typenschild"], ids["typenschild"], {
        "URIOfTheProduct": produktkennung(a),
        "ManufacturerName": h.name,
        "ManufacturerProductDesignation": a.bezeichnung,
        "AddressInformation": kontakt_elemente({
            "Company": h.name, "Street": f"{h.strasse} {h.hausnummer}", "Zipcode": h.plz, "CityTown": h.ort,
            "NationalCode": LAENDER_ALPHA2.get(h.land, h.land)}),
        "ManufacturerProductRoot": a.produktfamilie,
        "ManufacturerProductFamily": a.produktfamilie,
        "ManufacturerProductType": a.typ,
        "OrderCodeOfManufacturer": a.artikelnummer,
        "ProductArticleNumberOfManufacturer": a.artikelnummer,
        "YearOfConstruction": a.baujahr,
        "CountryOfOrigin": a.ursprungsland,
    })
    co2, luecken["CarbonFootprint"] = fuellen(DATEIEN["co2"], ids["co2"], {
        "ProductCarbonFootprints": [{
            "PcfCalculationMethods": ["EN 15804"],
            "PcfCO2eq": f"{a.pcf_kg_co2e_100m:.3f}",
            "ReferenceImpactUnitForCalculation": "piece",   # 1 Ring zu 100 m
            "QuantityOfMeasureForCalculation": "1",
            "LifeCyclePhases": ["A1-A3"],
            "PublicationDate": _iso(a.geaendert),
        }],
    })
    le = leistungserklaerung(a)
    dpp, luecken["DppMetadata"] = fuellen(DATEIEN["dpp"], ids["dpp"], {
        "digitalProductPassportId": f"urn:uuid:{uuid.uuid5(NAMESPACE_UUID, a.gtin14)}",
        "uniqueProductIdentifier": produktkennung(a),
        "granularity": "Model",
        "dppSchemaVersion": "IDTA 02099-1 1.0.2",
        "dppStatus": "Active",
        "lastUpdate": _iso(a.geaendert),
        "economicOperatorId": h.web,
        "contentSpecificationIds": [
            typenschild["semanticId"]["keys"][0]["value"],
            co2["semanticId"]["keys"][0]["value"],
            le["semanticId"]["keys"][0]["value"],
        ],
    })
    teilmodelle = [dpp, typenschild, co2, le]
    shell = {
        "modelType": "AssetAdministrationShell",
        "id": f"{BASIS}/aas/{a.gtin14}",
        "idShort": "Produktpass_" + a.artikelnummer.replace("-", "_"),
        "assetInformation": {
            "assetKind": "Type",
            "globalAssetId": produktkennung(a),
            "specificAssetIds": [
                {"name": "gtin", "value": a.gtin},
                {"name": "manufacturerPartId", "value": a.artikelnummer},
            ],
        },
        "submodels": [{"type": "ModelReference", "keys": [{"type": "Submodel", "value": sm["id"]}]}
                      for sm in teilmodelle],
    }
    return {"assetAdministrationShells": [shell], "submodels": teilmodelle}, luecken
