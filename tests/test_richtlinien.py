"""Richtlinien aus dem Policy Hub: Bedingungen und Aktion werden gleich gelesen, ob im ODRL des Policy Hub oder so,
wie der Konnektor sie zurückgibt (kompaktes JSON-LD). Darauf beruht die Prüfung im Ablauf, dass der Konnektor genau
die Bedingungen des Policy Hub durchsetzt."""
from datenraum.ablauf import MEMBERSHIP, aktion, aktion_iri, bedingungen

LINKS = MEMBERSHIP + ".credentialSubject.rolle"
WERTE = '["Elektrofachbetrieb","Planer"]'

# so liefert der Policy Hub eine Vertragsrichtlinie (GET /api/v1/policies/{id}/odrl, Kategorie CONTRACT)
HUB = {
    "@context": {"edc": "https://w3id.org/edc/v0.0.1/ns/", "@vocab": "https://w3id.org/edc/v0.0.1/ns/",
                 "odrl": "http://www.w3.org/ns/odrl/2/"},
    "@type": "PolicyDefinition", "@id": "con-x-ph-fachbetriebe-vertrag",
    "policy": {"@context": "http://www.w3.org/ns/odrl.jsonld", "@type": "Set",
               "odrl:permission": [{"odrl:action": {"@id": "odrl:use"}, "odrl:constraint": {"odrl:and": [{
                   "odrl:leftOperand": {"@id": LINKS}, "odrl:operator": {"@id": "odrl:isAnyOf"},
                   "odrl:rightOperand": WERTE}]}}],
               "odrl:prohibition": [], "odrl:obligation": []},
}
# so gibt der Konnektor sie zurück (GET /management/v3/policydefinitions/{id})
KONNEKTOR = {
    "@id": "con-x-ph-fachbetriebe-vertrag", "@type": "PolicyDefinition",
    "policy": {"@type": "odrl:Set", "odrl:permission": {"odrl:action": {"@id": "odrl:use"}, "odrl:constraint": {
        "odrl:and": [{"odrl:leftOperand": {"@id": LINKS}, "odrl:operator": {"@id": "odrl:isAnyOf"},
                      "odrl:rightOperand": WERTE}]}}, "odrl:prohibition": [], "odrl:obligation": []},
    "@context": {"@vocab": "https://w3id.org/edc/v0.0.1/ns/", "odrl": "http://www.w3.org/ns/odrl/2/"},
}


def test_bedingungen_gleich_in_beiden_formen():
    assert bedingungen(HUB) == bedingungen(KONNEKTOR) == {(LINKS, "isAnyOf", WERTE)}


def test_aktion_gekuerzt_und_wie_im_dokument():
    assert aktion(HUB) == aktion(KONNEKTOR) == "use"
    assert aktion_iri(HUB) == "odrl:use"


def test_andere_rolle_ist_eine_andere_bedingung():
    anders = {**KONNEKTOR, "policy": {**KONNEKTOR["policy"], "odrl:permission": {
        "odrl:action": {"@id": "odrl:use"}, "odrl:constraint": {"odrl:and": [{
            "odrl:leftOperand": {"@id": LINKS}, "odrl:operator": {"@id": "odrl:isAnyOf"},
            "odrl:rightOperand": '["Prüfstelle"]'}]}}}}
    assert bedingungen(anders) != bedingungen(HUB)
