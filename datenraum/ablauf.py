"""Der ganze Ablauf im Construct-X-Datenraum, Schritt für Schritt und gemessen.

Rollen (alle im lokalen Testbed von Construct-X, gebaut aus den öffentlichen Quellen):
  * Aussteller (Issuer-Wallet): stellt Mitgliedsnachweise aus (Verifiable Credential, Typ MembershipCredential).
  * Hersteller (Provider: Wallet + Konnektor): bietet Produktpässe als Datenangebot an.
  * Elektrobetrieb (Consumer: Wallet + Konnektor): findet die Angebote, schließt einen Vertrag, ruft den Pass ab.

  * Policy Hub (Construct-X): hält die Richtlinien des Herstellers; der Konnektor bekommt sie von dort als ODRL.
  * Katalog (Construct-X registry): der Hersteller meldet dort seine Gaia-X-Selbstbeschreibung an, angemeldet über
    DCP mit seinem Mitgliedsnachweis (Ergebnis in <ausgabe>/katalog.json, auch wenn der Katalog ablehnt).

Was gemessen wird, landet in <ausgabe>/ablauf.json: jeder Schritt mit Dauer und Ergebnis, dazu die Prüfungen
(liefert der PHP-Adapter dieselben Stammdaten wie die Datenbank? stammen die Richtlinien des Konnektors aus dem
Policy Hub? sieht der Betrieb nur, was er sehen darf? kommt der Pass unverändert an?) und die Negativproben (der
Konnektor des Herstellers nimmt keinen gesperrten Pass an; ohne passende Rolle gibt es keinen Vertrag; der Katalog
nimmt ohne Mitgliedsnachweis nichts an). Die Schritte folgen der Bruno-Sammlung des Testbeds
(script-collection/bruno/local-testbed); die Endpunkte sind dieselben.

Standardbibliothek, dazu wandler.quelle (mit pymysql) für den Vergleich der Stammdaten; läuft im Image des Dienstes.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

from wandler import bmecat, gaiax, quelle

ISSUER = "did:web:local-issuer-wallet:con-x-issuer"
BETRIEB = "did:web:consumer-wallet:user:consumer"      # Elektrobetrieb (Consumer)
HERSTELLER = "did:web:provider-wallet:user:provider"   # Hersteller (Provider)
SUPERUSER = "YWRtaW4.adminKey"                          # Superuser-Schlüssel des Testbeds (docker-compose.yaml)
VAULT, VAULT_TOKEN = "http://shared-vault:8200", "vaultsecret0123456789"
MEMBERSHIP = "https://w3id.org/constructx/credentials/v0.1/MembershipCredential"
ROLLE = MEMBERSHIP + ".credentialSubject.rolle"         # Merkmal im Nachweis, das die Richtlinien prüfen
NACHWEIS_FORMAT = os.environ.get("NACHWEIS_FORMAT", "VC2_0_JOSE")  # Mitgliedsnachweis als VC 2.0 (JOSE)
MGMT = {"betrieb": ("http://consumer-controlplane:9010/management", "cons-management-api-key"),
        "hersteller": ("http://provider-controlplane:9010/management", "prov-management-api-key")}
DSP = "http://provider-controlplane:9020/dsp/2025-1"
PROTOKOLL = "dataspace-protocol-http:2025-1"
EDC = {"@vocab": "https://w3id.org/edc/v0.0.1/ns/", "odrl": "http://www.w3.org/ns/odrl/2/"}

# Merkmale, die der Aussteller in den Mitgliedsnachweis schreibt (Entwickler-Bestätigung des Testbeds, Typ "dev").
MERKMALE = {
    BETRIEB: {"rolle": "Elektrofachbetrieb", "isConsumer": True, "isProvider": False},
    HERSTELLER: {"rolle": "Hersteller", "isConsumer": False, "isProvider": True},
    "default": {"rolle": "unbekannt", "isConsumer": False, "isProvider": False},
    "blackList": [],
}


def kontext(did: str) -> str:
    """Teilnehmerkontext wie im Testbed: alles nach did:web:<host>: mit '-' verbunden."""
    return "-".join(did.split(":")[3:])


class Fehler(RuntimeError):
    pass


def senden(methode: str, url: str, body=None, kopf: dict | None = None) -> tuple[int, bytes]:
    daten = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=daten, method=methode)
    req.add_header("Accept", "application/json")
    if daten is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (kopf or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=30) as antwort:
            return antwort.status, antwort.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def http(methode: str, url: str, body=None, kopf: dict | None = None, roh: bool = False, erwartet=(200, 201, 204)):
    status, inhalt = senden(methode, url, body, kopf)
    if status not in erwartet:
        raise Fehler(f"{methode} {url} -> HTTP {status}: {inhalt[:400]!r}")
    if roh:
        return inhalt
    return json.loads(inhalt) if inhalt else None


class Lauf:
    """Führt Schritte aus, misst sie und schreibt am Ende ablauf.json."""

    def __init__(self, ausgabe: pathlib.Path):
        self.ausgabe = ausgabe
        self.schritte: list[dict] = []
        self.pruefungen: list[dict] = []
        self.start = time.monotonic()

    def schritt(self, name: str, fn, *args, **kw):
        t0 = time.monotonic()
        try:
            ergebnis = fn(*args, **kw)
            self.schritte.append({"schritt": name, "ok": True, "sekunden": round(time.monotonic() - t0, 3)})
            print(f"  ok  {name} ({time.monotonic() - t0:.2f} s)", flush=True)
            return ergebnis
        except Exception as e:  # noqa: BLE001 - jeder Fehler wird protokolliert und beendet den Lauf
            self.schritte.append({"schritt": name, "ok": False, "sekunden": round(time.monotonic() - t0, 3),
                                  "fehler": str(e)[:600]})
            print(f"  FEHLER {name}: {e}", flush=True)
            self.schreiben()
            raise

    def pruefe(self, name: str, bedingung: bool, wert=None):
        self.pruefungen.append({"pruefung": name, "bestanden": bool(bedingung), "wert": wert})
        print(f"  {'✓' if bedingung else '✗'}  {name}" + (f": {wert}" if wert is not None else ""), flush=True)

    def schreiben(self, extra: dict | None = None):
        bericht = {
            "erzeugt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "gesamt_sekunden": round(time.monotonic() - self.start, 2),
            "schritte": self.schritte,
            "pruefungen": self.pruefungen,
            "alle_pruefungen_bestanden": all(p["bestanden"] for p in self.pruefungen) and bool(self.pruefungen),
        }
        bericht.update(extra or {})
        self.ausgabe.mkdir(parents=True, exist_ok=True)
        (self.ausgabe / "ablauf.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=2))
        return bericht


def warten(fn, sekunden: float = 60, pause: float = 1.0, was: str = "Bedingung"):
    ende = time.monotonic() + sekunden
    letzter = None
    while time.monotonic() < ende:
        try:
            ergebnis = fn()
            if ergebnis:
                return ergebnis
        except Fehler as e:
            letzter = e
        time.sleep(pause)
    raise Fehler(f"Zeitüberschreitung: {was} ({letzter})")


# ---- Identitäten ----------------------------------------------------------------------------------------------

def teilnehmer_anlegen(wallet: str, did: str, dienste: list[dict]) -> dict:
    ctx = kontext(did)
    return http("POST", f"http://{wallet}:15151/api/identity/v1beta/participants", {
        "roles": [], "serviceEndpoints": dienste, "active": True, "participantContextId": ctx, "did": did,
        "key": {"keyId": f"{did}#key-1", "privateKeyAlias": f"{did}-alias",
                "keyGeneratorParams": {"algorithm": "EdDSA", "curve": "Ed25519"}},
    }, {"x-api-key": SUPERUSER})


def aussteller_vorbereiten(lauf: Lauf) -> str:
    ctx = kontext(ISSUER)
    antwort = lauf.schritt("Aussteller: Teilnehmer und did:web anlegen", teilnehmer_anlegen, "local-issuer-wallet", ISSUER, [
        {"id": "IssuerIssuerService-ID", "type": "IssuerService",
         "serviceEndpoint": f"http://local-issuer-wallet:13132/api/issuance/v1beta/participants/{ctx}"},
        {"id": "IssuerCredentialService-ID", "type": "CredentialService",
         "serviceEndpoint": f"http://local-issuer-wallet:13131/api/credentials/v1/participants/{ctx}"}])
    schluessel = antwort["apiKey"].strip()
    basis = f"http://local-issuer-wallet:15152/api/issuer/v1beta/participants/{ctx}"
    kopf = {"x-api-key": schluessel}
    for did in (BETRIEB, HERSTELLER):
        lauf.schritt(f"Aussteller: Inhaber {kontext(did)} eintragen", http, "POST", f"{basis}/holders",
                     {"holderId": did, "did": did, "name": kontext(did)}, kopf)
    lauf.schritt("Aussteller: Bestätigung mit Rollen (Typ dev) anlegen", http, "POST", f"{basis}/attestations",
                 {"attestationType": "dev", "id": "rollen-1", "configuration": MERKMALE}, kopf)
    lauf.schritt("Aussteller: Nachweisart MembershipCredential festlegen", http, "POST", f"{basis}/credentialdefinitions", {
        "attestations": ["rollen-1"], "credentialType": MEMBERSHIP, "id": "mitglied-1", "jsonSchema": "{}",
        "jsonSchemaUrl": "https://example.com/schema/dev-credential.json",
        "mappings": [{"input": "content", "output": "credentialSubject", "required": True}],
        "rules": [], "format": NACHWEIS_FORMAT, "validity": 15552000}, kopf)
    return schluessel


def mitglied_vorbereiten(lauf: Lauf, wallet: str, did: str, geheimnis: str, rolle: str) -> str:
    ctx = kontext(did)
    antwort = lauf.schritt(f"{rolle}: Teilnehmer und did:web anlegen", teilnehmer_anlegen, wallet, did, [
        {"id": f"{ctx}-CredentialService", "type": "CredentialService",
         "serviceEndpoint": f"http://{wallet}:13131/api/credentials/v1/participants/{ctx}"},
        {"id": f"{ctx}-IssuerService", "type": "IssuerService",
         "serviceEndpoint": f"http://{wallet}:13132/api/issuance/v1beta/participants/{ctx}"}])
    schluessel, sts = antwort["apiKey"].strip(), antwort["clientSecret"].strip()
    lauf.schritt(f"{rolle}: STS-Geheimnis in den Vault", http, "POST", f"{VAULT}/v1/secret/data/{geheimnis}",
                 {"data": {"content": sts}}, {"X-Vault-Token": VAULT_TOKEN})
    did_doc = lauf.schritt(f"{rolle}: DID-Dokument abrufen (did:web)", http, "GET",
                           f"http://{wallet}/{did.split(':', 3)[3].replace(':', '/')}/did.json")
    lauf.schritt(f"{rolle}: Mitgliedsnachweis beim Aussteller anfordern", http, "POST",
                 f"http://{wallet}:15151/api/identity/v1beta/participants/{ctx}/credentials/request",
                 {"issuerDid": ISSUER, "credentials": [{"format": NACHWEIS_FORMAT, "type": MEMBERSHIP, "id": "mitglied-1"}]},
                 {"x-api-key": schluessel})
    return did_doc


def nachweise(wallet: str) -> list:
    return http("GET", f"http://{wallet}:15151/api/identity/v1beta/credentials", kopf={"x-api-key": SUPERUSER}) or []


# ---- Angebot des Herstellers ---------------------------------------------------------------------------------

def rolle_ist(werte: list[str]) -> dict:
    return {"@context": "http://www.w3.org/ns/odrl.jsonld", "@type": "Set", "permission": [{
        "action": "use", "constraint": [{"leftOperand": ROLLE, "operator": "isAnyOf",
                                         "rightOperand": json.dumps(werte, ensure_ascii=False)}]}],
        "prohibition": [], "obligation": []}


# Richtlinien des Herstellers: angelegt und gepflegt im Policy Hub (Construct-X), von dort als ODRL in den Konnektor.
# Name: (Kategorie im Policy Hub, Rollen aus dem Mitgliedsnachweis, Klartext)
RICHTLINIEN = {
    "mitglieder-zugang": ("ACCESS", ["Elektrofachbetrieb", "Planer", "Hersteller", "Prüfstelle"],
                          "Sichtbar im Katalog für alle Mitglieder des Datenraums mit einer der Rollen "
                          "Elektrofachbetrieb, Planer, Hersteller oder Prüfstelle."),
    "fachbetriebe-vertrag": ("CONTRACT", ["Elektrofachbetrieb", "Planer"],
                             "Einen Vertrag erhalten nur Mitglieder mit der Rolle Elektrofachbetrieb oder Planer."),
    "pruefstellen-zugang": ("ACCESS", ["Prüfstelle"], "Sichtbar nur für Mitglieder mit der Rolle Prüfstelle."),
    "pruefstellen-vertrag": ("CONTRACT", ["Prüfstelle"], "Einen Vertrag erhalten nur Mitglieder mit der Rolle Prüfstelle."),
}
POLICY_HUB = "http://policy-hub:8080/api/v1/policies"
HUB_KOPF = {"Authorization": "Basic " + base64.b64encode(b"hersteller:nur-lokal-im-testnetz").decode()}


def bedingungen(knoten) -> set[tuple[str, str, str]]:
    """Alle atomaren Bedingungen (linker Operand, Operator, rechter Operand) einer Richtlinie, gleich ob im Format des
    Policy Hub (odrl:…, @id) oder so, wie der Konnektor sie zurückgibt (kompaktes JSON-LD)."""
    def wert(x):
        x = x[0] if isinstance(x, list) and len(x) == 1 else x
        x = x.get("@id", x.get("@value", x)) if isinstance(x, dict) else x
        return str(x)
    gefunden = set()
    if isinstance(knoten, dict):
        links = next((v for k, v in knoten.items() if k.split(":")[-1].split("/")[-1] == "leftOperand"), None)
        if links is not None:
            op = next(v for k, v in knoten.items() if k.split(":")[-1].split("/")[-1] == "operator")
            rechts = next(v for k, v in knoten.items() if k.split(":")[-1].split("/")[-1] == "rightOperand")
            gefunden.add((wert(links), re.split(r"[:/#]", wert(op))[-1], wert(rechts)))
        for v in knoten.values():
            gefunden |= bedingungen(v)
    elif isinstance(knoten, list):
        for v in knoten:
            gefunden |= bedingungen(v)
    return gefunden


def aktion(knoten) -> str | None:
    """Die Aktion der (ersten) Erlaubnis, auf ihr letztes Glied gekürzt (use, access)."""
    text = json.dumps(knoten)
    treffer = re.search(r'"(?:odrl:)?action"\s*:\s*(?:\[\s*)?(?:\{\s*"@id"\s*:\s*)?"([^"]+)"', text)
    return re.split(r"[:/#]", treffer.group(1))[-1] if treffer else None


def aktion_iri(knoten) -> str | None:
    """Die Aktion der (ersten) Erlaubnis, wie sie im Dokument steht."""
    treffer = re.search(r'"(?:odrl:)?action"\s*:\s*(?:\[\s*)?(?:\{\s*"@id"\s*:\s*)?"([^"]+)"', json.dumps(knoten))
    return treffer.group(1) if treffer else None


def richtlinien_aus_policy_hub(lauf: Lauf) -> dict:
    """Legt die Richtlinien im Policy Hub an, holt sie dort als ODRL ab, setzt sie unverändert im Konnektor des
    Herstellers und vergleicht danach, was der Konnektor gespeichert hat, mit dem, was der Policy Hub liefert."""
    url, key = MGMT["hersteller"]
    kopf = {"x-api-key": key}
    ergebnis = {}
    for name, (kategorie, rollen, text) in RICHTLINIEN.items():
        angelegt = lauf.schritt(f"Policy Hub: Richtlinie '{name}' anlegen ({kategorie})", http, "POST", POLICY_HUB, {
            "policyId": f"con-x-ph-{name}", "category": kategorie, "logicalOperator": "AND", "legalText": text,
            "constraints": [{"type": "CREDENTIAL_ATTRIBUTE", "rules": [{
                "credentialType": MEMBERSHIP, "attributePath": "rolle", "operator": "isAnyOf", "values": rollen}]}]},
            HUB_KOPF)
        odrl = lauf.schritt(f"Policy Hub: '{name}' als ODRL abrufen", http, "GET",
                            f"{POLICY_HUB}/{angelegt['id']}/odrl", kopf=HUB_KOPF)
        # Erst genau so, wie der Policy Hub sie liefert. Zugangsrichtlinien tragen dort die Catena-X-Aktion
        # „access“, die der Construct-X-Konnektor (79dc21c) keinem Bereich zuordnet (HTTP 400); dann wird nur die
        # Aktion auf odrl:use gesetzt, die Bedingungen bleiben unverändert. Beides steht in ablauf.json.
        code, antwort = lauf.schritt(f"Hersteller: Richtlinie '{odrl['@id']}' unverändert in den Konnektor", senden,
                                     "POST", f"{url}/v3/policydefinitions", odrl, kopf)
        anpassung = None
        if code == 400 and b"is not bound to any scopes" in antwort:
            anpassung = {"http": code, "meldung": antwort.decode(errors="replace")[:300], "aktion": "odrl:use"}
            angepasst = json.loads(json.dumps(odrl).replace(f'"{aktion_iri(odrl)}"', '"odrl:use"'))
            lauf.schritt(f"Hersteller: Richtlinie '{odrl['@id']}' mit Aktion odrl:use in den Konnektor", http, "POST",
                         f"{url}/v3/policydefinitions", angepasst, kopf)
        elif code not in (200, 201, 204):
            raise Fehler(f"Richtlinie {odrl['@id']}: HTTP {code}: {antwort[:300]!r}")
        gespeichert = http("GET", f"{url}/v3/policydefinitions/{odrl['@id']}", kopf=kopf)
        ergebnis[name] = {"policy_hub_id": angelegt["id"], "policyId": odrl["@id"], "kategorie": kategorie,
                          "anpassung_aktion": anpassung,
                          "aktion_hub": aktion(odrl), "aktion_konnektor": aktion(gespeichert),
                          "bedingungen_hub": sorted(bedingungen(odrl)),
                          "bedingungen_konnektor": sorted(bedingungen(gespeichert))}
    gleich = all(r["bedingungen_hub"] and r["bedingungen_hub"] == r["bedingungen_konnektor"]
                 and (r["aktion_hub"] == r["aktion_konnektor"] or (r["anpassung_aktion"] and r["aktion_konnektor"] == "use"))
                 for r in ergebnis.values())
    angepasst = sum(1 for r in ergebnis.values() if r["anpassung_aktion"])
    lauf.pruefe("Richtlinien des Konnektors stammen aus dem Policy Hub (Bedingungen unverändert)", gleich,
                f"{sum(1 for r in ergebnis.values() if r['bedingungen_hub'] == r['bedingungen_konnektor'])} von "
                f"{len(ergebnis)} mit denselben Bedingungen; {len(ergebnis) - angepasst} unverändert angenommen, "
                f"{angepasst} mit Aktion odrl:use statt access")
    return ergebnis


def angebot_anlegen(lauf: Lauf, angebote: list[dict]) -> None:
    url, key = MGMT["hersteller"]
    kopf = {"x-api-key": key}
    for a in angebote:
        lauf.schritt(f"Hersteller: Datenangebot '{a['id']}' anlegen", http, "POST", f"{url}/v3/assets", {
            "@context": EDC, "@id": a["id"],
            "properties": {"name": a["name"], "contenttype": a.get("typ", "application/json"),
                           "description": a.get("beschreibung", ""), "pruefstatus": a["pruefstatus"]},
            "dataAddress": {"type": "HttpData", "baseUrl": a["url"], "proxyPath": "true",
                            "proxyQueryParams": "true"}}, kopf)
        lauf.schritt(f"Hersteller: Vertragsangebot für '{a['id']}'", http, "POST", f"{url}/v3/contractdefinitions", {
            "@context": EDC, "@id": f"vertrag-{a['id']}", "accessPolicyId": a["zugang"],
            "contractPolicyId": a["vertrag"],
            "assetsSelector": [{"operandLeft": "https://w3id.org/edc/v0.0.1/ns/id", "operator": "=",
                                "operandRight": a["id"]}]}, kopf)


# ---- Abruf durch den Elektrobetrieb --------------------------------------------------------------------------

def katalog(seite: str = "betrieb") -> list[dict]:
    url, key = MGMT[seite]
    antwort = http("POST", f"{url}/v3/catalog/request", {
        "@context": EDC, "counterPartyAddress": DSP, "counterPartyId": HERSTELLER, "protocol": PROTOKOLL},
        {"x-api-key": key})
    daten = antwort.get("dataset", antwort.get("dcat:dataset", []))
    return daten if isinstance(daten, list) else [daten]


def angebot(datensatz: dict, asset: str) -> dict:
    """Das Angebot genau so, wie es im Katalog steht (mit Regeln), ergänzt um Anbieter und Ziel.

    Der Vertrag kommt nur zustande, wenn die Vereinbarung dem Angebot gleicht; darum geht das ganze Angebot zurück,
    nicht nur seine Kennung.
    """
    regeln = datensatz.get("hasPolicy", datensatz.get("odrl:hasPolicy"))
    regeln = regeln if isinstance(regeln, list) else [regeln]
    offer = {k: v for k, v in next(r for r in regeln if r and r.get("@id")).items() if k != "@context"}
    # Der Katalog spricht die DSP-2025-1-Begriffe (Offer, permission, constraint …); das sind die ODRL-Begriffe.
    offer.update({"@context": "http://www.w3.org/ns/odrl.jsonld", "assigner": HERSTELLER, "target": asset})
    return offer


def verhandeln(offer: dict, seite: str = "betrieb") -> str:
    url, key = MGMT[seite]
    antwort = http("POST", f"{url}/v3/contractnegotiations", {
        "@context": EDC, "@type": "ContractRequest", "counterPartyAddress": DSP, "connectorId": HERSTELLER,
        "protocol": PROTOKOLL, "policy": offer}, {"x-api-key": key})
    return antwort["@id"]


def verhandlung(nid: str, seite: str = "betrieb") -> dict:
    url, key = MGMT[seite]
    return http("GET", f"{url}/v3/contractnegotiations/{nid}", kopf={"x-api-key": key})


def uebertragen(vertrag: str) -> str:
    url, key = MGMT["betrieb"]
    return http("POST", f"{url}/v3/transferprocesses", {
        "@context": {"edc": "https://w3id.org/edc/v0.0.1/ns/"}, "@type": "TransferRequestDto", "protocol": PROTOKOLL,
        "contractId": vertrag, "counterPartyAddress": DSP, "connectorId": HERSTELLER,
        "transferType": "HttpData-PULL"}, {"x-api-key": key})["@id"]


def edr(tid: str) -> dict:
    url, key = MGMT["betrieb"]
    return http("GET", f"{url}/v3/edrs/{tid}/dataaddress", kopf={"x-api-key": key})


def abrufen(lauf: Lauf, asset: str, pfad: str = "") -> tuple[bytes, dict]:
    daten = warten(katalog, 30, 1, "Katalog")
    eintrag = next((d for d in daten if d.get("@id") == asset or d.get("id") == asset), None)
    if eintrag is None:
        raise Fehler(f"'{asset}' nicht im Katalog")
    nid = lauf.schritt(f"Betrieb: Vertrag für '{asset}' verhandeln (DSP)", verhandeln, angebot(eintrag, asset))
    ende = lauf.schritt(f"Betrieb: Vertrag '{asset}' abgeschlossen?", warten,
                        lambda: (v := verhandlung(nid)).get("state") in ("FINALIZED", "TERMINATED") and v,
                        60, 1, "Verhandlung")
    if ende.get("state") != "FINALIZED":
        return b"", ende
    tid = lauf.schritt(f"Betrieb: Übertragung '{asset}' starten (HttpData-PULL)", uebertragen,
                       ende["contractAgreementId"])
    adresse = lauf.schritt(f"Betrieb: Zugangstoken (EDR) für '{asset}'", warten, lambda: edr(tid), 60, 1, "EDR")
    endpunkt = adresse.get("endpoint") or adresse.get("https://w3id.org/edc/v0.0.1/ns/endpoint")
    token = adresse.get("authorization") or adresse.get("https://w3id.org/edc/v0.0.1/ns/authorization")
    inhalt = lauf.schritt(f"Betrieb: '{asset}' über die Data Plane abrufen", http, "GET", endpunkt.rstrip("/") + pfad,
                          kopf={"Authorization": token}, roh=True)
    return inhalt, ende


# ---- Bestandsplattform: PHP-Adapter gegen die Datenbank --------------------------------------------------------

def stammdaten_vergleichen(lauf: Lauf, dsn: str, rest: str, dienst: str) -> dict:
    """Liest die Stammdaten zweimal, direkt aus der Datenbank und über den REST-Adapter (PHP), und vergleicht Feld
    für Feld (Wert und Typ). Dazu: Liest der Produktpass-Dienst wirklich über den Adapter?"""
    db = lauf.schritt("Bestandsplattform: Stammdaten direkt aus der Datenbank lesen", quelle.lesen, dsn)
    ueber_rest = lauf.schritt("Bestandsplattform: Stammdaten über den REST-Adapter (PHP) lesen", quelle.lesen_rest, rest)
    v = quelle.vergleichen(db, ueber_rest)
    herkunft = http("GET", f"{dienst}/gesund")
    gleich = not v["abweichungen"] and v["felder"] > 0
    wert = (f"{v['felder']} Felder gleich ({v['artikel']} Artikel, {v['hersteller']} Hersteller); "
            f"Produktpass-Dienst liest über {herkunft.get('quelle')}") if gleich else "; ".join(v["abweichungen"][:5])
    lauf.pruefe("REST-Adapter (PHP) liefert dieselben Stammdaten wie die Datenbank",
                gleich and herkunft.get("quelle") == "rest", wert)
    return {**v, "dienst": {k: herkunft.get(k) for k in ("quelle", "adresse")}}


# ---- Produktkatalog als BMEcat mit ETIM-Merkmalen ----------------------------------------------------------------

BMECAT = pathlib.Path(bmecat.__file__).resolve().parents[1] / "daten" / "bmecat" / "kabel-beispiel.xml"


def bmecat_pruefen(lauf: Lauf, dsn: str, dienst: str, ausgabe: pathlib.Path) -> dict:
    """Derselbe Bestand als BMEcat-Katalog mit ETIM-Merkmalen (erfundene Beispieldaten): wandeln, prüfen, Feld für
    Feld mit der Bestandsdatenbank vergleichen und jede freigegebene Verwaltungsschale mit der des Produktpass-Dienstes
    (der aus der Datenbank liest). Ergebnis in bmecat.json."""
    db = quelle.lesen(dsn)
    bericht, paesse = lauf.schritt("Hersteller: BMEcat-Katalog (ETIM-Merkmale) in Produktpässe wandeln und prüfen",
                                   bmecat.wandeln, BMECAT, os.environ.get("ONTOLOGIEN", "/opt/constructx-ontologies"), db)
    gleich_aas = [p.id for p in paesse if p.freigegeben
                  and json.loads(json.dumps(p.umgebung)) == http("GET", f"{dienst}/aas/{p.id}")]
    frei = [p.id for p in paesse if p.freigegeben]
    bericht["verwaltungsschalen_gleich_wie_dienst"] = gleich_aas
    v = bericht["vergleich"]
    ausgabe.mkdir(parents=True, exist_ok=True)
    (ausgabe / "bmecat.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=2, default=str))
    ok = (bericht["gewandelt"] == bericht["produkte"] and not bericht["fehler"] and not bericht["merkmale_nicht_abgebildet"]
          and not v["abweichungen"] and v["felder"] > 0 and frei and sorted(gleich_aas) == sorted(frei))
    lauf.pruefe("BMEcat-Katalog (ETIM) gewandelt: alle Artikel, alle Merkmale abgebildet, gleich wie aus der Datenbank", ok,
                f"{bericht['gewandelt']} von {bericht['produkte']} Artikeln, {bericht['merkmale_abgebildet']} von "
                f"{bericht['merkmale']} Merkmalen abgebildet; Feld für Feld gleich wie die Bestandsdatenbank "
                f"({v['felder']} Felder, {len(v['abweichungen'])} Abweichungen); {len(gleich_aas)} von {len(frei)} "
                f"freigegebenen Verwaltungsschalen gleich wie im Produktpass-Dienst, "
                f"{bericht['produkte'] - len(frei)} gesperrt")
    return {k: bericht[k] for k in ("produkte", "gewandelt", "merkmale", "merkmale_abgebildet")}


# ---- Katalog (Construct-X registry) ------------------------------------------------------------------------------

KATALOG, KATALOG_DID = "http://katalog:8081", "did:web:katalog-did"
SCOPE_MITGLIED = f"org.eclipse.dspace.dcp.vc.type:{MEMBERSHIP}:read"
STS = {"betrieb": ("http://consumer-wallet:9292/api/sts/token", BETRIEB, "consumersecret"),
       "hersteller": ("http://provider-wallet:9292/api/sts/token", HERSTELLER, "providersecret")}
# Der Katalog legt jede Aussage als Tripel-Term ab, verbunden mit der registrierten Beschreibung
# (<<( s p o )>> cred:credentialSubject <beschreibung>); Fuseki 6 (RDF 1.2) liest Tripel-Terme nur in dieser
# Schreibweise, << s p o >> ist dort ein Reifier und findet nichts.
SUCHE = """PREFIX gx: <https://w3id.org/gaia-x/development#>
PREFIX schema: <https://schema.org/>
PREFIX cred: <https://www.w3.org/2018/credentials#>
SELECT DISTINCT ?angebot ?name ?beschreibung WHERE {
  <<( ?angebot a gx:ServiceOffering )>> cred:credentialSubject ?beschreibung .
  <<( ?angebot schema:name ?name )>> cred:credentialSubject ?beschreibung .
  FILTER(CONTAINS(LCASE(STR(?name)), "produktpass"))
}"""


def sts_token(seite: str, audience: str, scope: str = SCOPE_MITGLIED) -> str:
    """DCP-Token (Self-Issued ID Token) aus dem Secure Token Service der eigenen Wallet, wie es auch der Konnektor
    holt: Client-Credentials mit dem STS-Geheimnis aus dem Vault, Zugriff auf den Mitgliedsnachweis (scope)."""
    url, did, alias = STS[seite]
    geheimnis = http("GET", f"{VAULT}/v1/secret/data/{alias}", kopf={"X-Vault-Token": VAULT_TOKEN})["data"]["data"]["content"]
    form = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": did, "client_secret": geheimnis,
                                   "audience": audience, "bearer_access_scope": scope}).encode()
    req = urllib.request.Request(url, data=form, method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=30) as antwort:
        return json.loads(antwort.read())["access_token"]


def senden_roh(methode: str, url: str, daten: bytes, typ: str, kopf: dict) -> tuple[int, str]:
    req = urllib.request.Request(url, data=daten, method=methode, headers={"Content-Type": typ, "Accept": "application/json", **kopf})
    try:
        with urllib.request.urlopen(req, timeout=60) as antwort:
            return antwort.status, antwort.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")


def katalog_probe(lauf: Lauf, ausgabe: pathlib.Path) -> dict:
    """Die Gaia-X-Selbstbeschreibung im Katalog registrieren und wiederfinden, angemeldet über DCP mit dem
    Mitgliedsnachweis aus der eigenen Wallet. Ergebnis in katalog.json, auch wenn der Katalog ablehnt."""
    selbst = json.dumps(gaiax.selbstbeschreibung()).encode()
    ohne = lauf.schritt("Katalog: Selbstbeschreibung ohne Mitgliedsnachweis registrieren (Gegenprobe)", senden_roh,
                        "POST", f"{KATALOG}/assets", selbst, "application/ld+json", {})
    token = lauf.schritt("Hersteller: DCP-Token für den Katalog aus der eigenen Wallet (STS)", sts_token,
                         "hersteller", KATALOG_DID)
    mit = lauf.schritt("Hersteller: Selbstbeschreibung im Katalog registrieren (DCP)", senden_roh, "POST",
                       f"{KATALOG}/assets", selbst, "application/ld+json", {"Authorization": f"Bearer {token}"})
    suche_ohne = lauf.schritt("Katalog: suchen ohne Mitgliedsnachweis (Gegenprobe)", senden_roh, "POST",
                              f"{KATALOG}/query", SUCHE.encode(), "application/sparql-query", {})
    suche = (None, "")
    if mit[0] in (200, 201):
        suche = lauf.schritt("Betrieb: im Katalog nach 'Produktpass' suchen (SPARQL, DCP)", senden_roh, "POST",
                             f"{KATALOG}/query", SUCHE.encode(), "application/sparql-query",
                             {"Authorization": f"Bearer {sts_token('betrieb', KATALOG_DID)}"})
    gefunden = suche[0] == 200 and "produktpass-dienst" in suche[1]
    treffer = None
    if suche[0] == 200:
        try:
            treffer = [{k: (v.get("value") if isinstance(v, dict) else v) for k, v in z.items()}
                       for z in json.loads(suche[1]).get("items", [])]
        except (ValueError, AttributeError):
            treffer = None
    lauf.pruefe("Katalog (Construct-X registry) nimmt ohne Mitgliedsnachweis nichts an und beantwortet keine Suche",
                ohne[0] == 401 and suche_ohne[0] == 401,
                f"Registrieren: HTTP {ohne[0]}, Suche: HTTP {suche_ohne[0]}")
    lauf.pruefe("Katalog: Hersteller registriert sein Dienstangebot (Gaia-X), angemeldet über DCP mit dem "
                "Mitgliedsnachweis aus seiner Wallet", mit[0] in (200, 201), f"HTTP {mit[0]}")
    lauf.pruefe("Katalog: Elektrobetrieb findet das Angebot per Suche (SPARQL, angemeldet über DCP)", gefunden,
                f"HTTP {suche[0]}, {len(treffer or [])} Treffer" if suche[0] else "nicht gesucht")
    ergebnis = {
        "katalog": "Construct-X registry 922a952 (Federated Catalogue von Eclipse XFSC), Anpassungen für das Testbed: "
                   "bau/katalog-testbed.patch (jede hinter einem Schalter -Dfc.compat.*)",
        "ohne_mitgliedsnachweis": {"registrieren_http": ohne[0], "suche_http": suche_ohne[0]},
        "registrieren_mit_dcp": {"http": mit[0], "antwort": mit[1][:300]},
        "registriert": mit[0] in (200, 201),
        "suche": {"http": suche[0], "abfrage": SUCHE, "treffer": treffer,
                  "antwort": None if treffer is not None else suche[1][:600]} if suche[0] else None,
        "gefunden": gefunden,
        "befund": None if gefunden else (
            "Registrieren oder Suchen ist in diesem Lauf nicht gelungen; Grund im Katalog-Log (katalog-log.txt) und "
            "in den Antworten oben."),
    }
    (ausgabe / "katalog.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2))
    return ergebnis


# ---- Negativproben ---------------------------------------------------------------------------------------------

def gesperrt_anbieten(lauf: Lauf, gesperrt: dict, dienst: str) -> dict:
    """Der Hersteller versucht, einen gesperrten Pass doch anzubieten: einmal mit Prüfstatus „gesperrt“, einmal ohne
    Prüfstatus. Die Erweiterung im Konnektor (edc-erweiterung/) muss beides abweisen, das Angebot darf nicht entstehen."""
    url, key = MGMT["hersteller"]
    asset = f"produktpass-{gesperrt['id']}"
    antworten = {}
    for status in ("gesperrt", None):
        merkmale = {"name": f"Digitaler Produktpass {gesperrt['bezeichnung']}", "contenttype": "application/json"}
        if status:
            merkmale["pruefstatus"] = status
        art = f"Prüfstatus '{status}'" if status else "ohne Prüfstatus"
        code, inhalt = lauf.schritt(f"Negativprobe: Hersteller bietet den gesperrten Pass an ({art})", senden, "POST",
                                    f"{url}/v3/assets", {"@context": EDC, "@id": asset, "properties": merkmale,
                                                         "dataAddress": {"type": "HttpData",
                                                                         "baseUrl": f"{dienst}/aas/{gesperrt['id']}"}},
                                    {"x-api-key": key})
        antworten[art] = {"http": code, "antwort": inhalt.decode(errors="replace")[:400]}
    danach, _ = senden("GET", f"{url}/v3/assets/{asset}", kopf={"x-api-key": key})
    abgewiesen = all(x["http"] == 400 and "freigegeben" in x["antwort"] for x in antworten.values())
    lauf.pruefe("Konnektor-Erweiterung (Java) weist den gesperrten Pass ab", abgewiesen and danach == 404,
                ", ".join(f"{k}: HTTP {x['http']}" for k, x in antworten.items()) + f"; Angebot danach: HTTP {danach}")
    return {"asset": asset, "antworten": antworten, "angebot_danach_http": danach}


def offer_id(definition: str, asset: str) -> str:
    """Kennung eines Vertragsangebots, wie EDC sie bildet: Base64 von Vertragsangebot, Datenangebot und Zufallswert."""
    b64 = lambda t: base64.b64encode(t.encode()).decode()  # noqa: E731
    return f"{b64(definition)}:{b64(asset)}:{b64(str(uuid.uuid4()))}"


def ohne_vertrag(lauf: Lauf, name: str, offer: dict, seite: str) -> dict:
    """Verhandelt und erwartet, dass die Verhandlung ohne Vertrag endet (TERMINATED, keine Vereinbarung). Den Grund
    nennt der Konnektor des Herstellers in seiner DSP-Antwort: welche Regel (Bereich) nicht erfüllt ist."""
    nid = lauf.schritt(f"{name}: Vertrag verhandeln (DSP)", verhandeln, offer, seite)
    ende = lauf.schritt(f"{name}: Verhandlung beendet?", warten,
                        lambda: (v := verhandlung(nid, seite)).get("state") in ("FINALIZED", "TERMINATED") and v,
                        60, 1, "Verhandlung")
    detail = str(ende.get("errorDetail", ""))
    i = detail.find("Contract offer is not valid")
    grund = detail[i:].split('"]')[0][:400] if i >= 0 else detail[:400]
    bereich = re.search(r"Policy in scope (\S+) not fulfilled", grund)
    return {"verhandlung": nid, "state": ende.get("state"), "vertrag": ende.get("contractAgreementId"),
            "regel_nicht_erfuellt": bereich.group(1) if bereich else None, "grund": grund}


def ohne_vertrag_pruefen(lauf: Lauf, name: str, r: dict, bereich: str, rolle: str) -> None:
    """Bestanden nur, wenn kein Vertrag entstand und genau die erwartete Rollenregel der Grund war."""
    lauf.pruefe(name, r["state"] == "TERMINATED" and not r["vertrag"] and r["regel_nicht_erfuellt"] == bereich
                and rolle in r["grund"], f"Verhandlung {r['state']}, kein Vertrag; Regel '{r['regel_nicht_erfuellt']}' "
                                         f"nicht erfüllt")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--ausgabe", type=pathlib.Path, default=pathlib.Path("nachweis/lauf"))
    p.add_argument("--dienst", default="http://produktpass-dienst:8000", help="Produktpass-Dienst im Testnetz")
    p.add_argument("--bestand-dsn", default=os.environ.get("BESTAND_DSN"), help="Bestandsdatenbank (Vergleich)")
    p.add_argument("--rest", default=os.environ.get("BESTAND_REST", "http://adapter-php:8080"), help="PHP-Adapter")
    a = p.parse_args(argv)
    lauf = Lauf(a.ausgabe)
    print("Datenraum-Ablauf startet", flush=True)

    # 1. Identitäten und Nachweise
    aussteller_vorbereiten(lauf)
    doc_b = mitglied_vorbereiten(lauf, "consumer-wallet", BETRIEB, "consumersecret", "Elektrobetrieb")
    doc_h = mitglied_vorbereiten(lauf, "provider-wallet", HERSTELLER, "providersecret", "Hersteller")
    lauf.pruefe("DID-Dokumente über did:web abrufbar", doc_b.get("id") == BETRIEB and doc_h.get("id") == HERSTELLER)
    vc_b = lauf.schritt("Elektrobetrieb: Mitgliedsnachweis ausgestellt?", warten, lambda: nachweise("consumer-wallet"),
                        60, 1.5, "Nachweis Betrieb")
    vc_h = lauf.schritt("Hersteller: Mitgliedsnachweis ausgestellt?", warten, lambda: nachweise("provider-wallet"),
                        60, 1.5, "Nachweis Hersteller")
    lauf.pruefe("Beide Seiten halten einen MembershipCredential des Ausstellers",
                any(MEMBERSHIP in json.dumps(v) for v in vc_b) and any(MEMBERSHIP in json.dumps(v) for v in vc_h))

    # 2. Bestandsplattform: der Dienst liest über den PHP-Adapter; der Adapter liefert dasselbe wie die Datenbank
    vergleich = stammdaten_vergleichen(lauf, a.bestand_dsn, a.rest, a.dienst)
    # 2a. Derselbe Bestand als BMEcat-Katalog mit ETIM-Merkmalen (Austauschformat des Großhandels)
    bmecat_ergebnis = bmecat_pruefen(lauf, a.bestand_dsn, a.dienst, a.ausgabe)

    # 2b. Katalog: Selbstbeschreibung des Angebots registrieren und wiederfinden (Construct-X registry, DCP)
    katalog_ergebnis = katalog_probe(lauf, a.ausgabe)

    # 3. Angebote des Herstellers: Produktpässe aus dem Produktpass-Dienst, Prüfbericht nur für Prüfstellen
    # Alle Pässe mit ihren Prüfergebnissen, auch die gesperrten, als Ergebnisdatei
    alle = http("GET", f"{a.dienst}/api/paesse?alle=true")
    a.ausgabe.mkdir(parents=True, exist_ok=True)
    (a.ausgabe / "paesse.json").write_text(json.dumps(alle, ensure_ascii=False, indent=2))
    lauf.pruefe("Gesperrte Pässe werden nicht angeboten", all(p["freigegeben"] for p in http("GET", f"{a.dienst}/api/paesse")),
                f"{sum(not p['freigegeben'] for p in alle)} von {len(alle)} gesperrt")
    paesse = http("GET", f"{a.dienst}/api/paesse")
    angebote = [{"id": f"produktpass-{x['id']}", "name": f"Digitaler Produktpass {x['bezeichnung']}",
                 "beschreibung": "Verwaltungsschale (AAS) mit DPP-Metadaten, Typenschild, CO2-Fußabdruck, "
                                 "Leistungserklärung", "url": f"{a.dienst}/aas/{x['id']}",
                 "zugang": "con-x-ph-mitglieder-zugang", "vertrag": "con-x-ph-fachbetriebe-vertrag",
                 "pruefstatus": "freigegeben" if x["freigegeben"] else "gesperrt"} for x in paesse]
    angebote.append({"id": "pruefbericht-brandverhalten", "name": "Prüfbericht Brandverhalten (nur Prüfstellen)",
                     "url": f"{a.dienst}/api/pruefbericht", "zugang": "con-x-ph-pruefstellen-zugang",
                     "vertrag": "con-x-ph-pruefstellen-vertrag",
                     "pruefstatus": "freigegeben"})
    richtlinien = richtlinien_aus_policy_hub(lauf)
    angebot_anlegen(lauf, angebote)
    # Negativprobe: Der Konnektor selbst nimmt keinen gesperrten Pass an (Java-Erweiterung), auch wenn jemand am
    # Produktpass-Dienst vorbei anbietet.
    gesperrt = [x for x in alle if not x["freigegeben"]]
    proben = {"gesperrt_anbieten": gesperrt_anbieten(lauf, gesperrt[0], a.dienst)} if gesperrt else {}

    # 4. Elektrobetrieb: Katalog, Vertrag, Abruf, Gegenprüfung
    sichtbar = {d.get("@id") or d.get("id") for d in lauf.schritt("Betrieb: Katalog des Herstellers abrufen (DSP)",
                                                                  warten, katalog, 30, 1, "Katalog")}
    erwartet = {x["id"] for x in angebote if x["zugang"] == "con-x-ph-mitglieder-zugang"}
    lauf.pruefe("Katalog zeigt alle Produktpässe", erwartet <= sichtbar, sorted(sichtbar))
    lauf.pruefe("Katalog verbirgt den Prüfbericht (nur für Prüfstellen)", "pruefbericht-brandverhalten" not in sichtbar)

    ergebnisse = []
    for x in paesse:
        asset = f"produktpass-{x['id']}"
        inhalt, ende = abrufen(lauf, asset)
        direkt = http("GET", f"{a.dienst}/aas/{x['id']}", roh=True)
        gleich = hashlib.sha256(inhalt).hexdigest() == hashlib.sha256(direkt).hexdigest()
        lauf.pruefe(f"'{asset}': Vertrag abgeschlossen und Pass unverändert angekommen (SHA-256)",
                    ende.get("state") == "FINALIZED" and gleich, hashlib.sha256(inhalt).hexdigest()[:16])
        ergebnisse.append({"asset": asset, "bytes": len(inhalt), "sha256": hashlib.sha256(inhalt).hexdigest(),
                           "vertrag": ende.get("contractAgreementId")})
        (a.ausgabe / "abgerufen").mkdir(parents=True, exist_ok=True)
        (a.ausgabe / "abgerufen" / f"{asset}.json").write_bytes(inhalt)

    # 5. Negativproben zum Vertrag: ohne passende Rolle kein Vertrag
    # a) Ein Mitglied ohne Fachbetriebs-Rolle: der Hersteller selbst (Rolle „Hersteller“) fragt beim eigenen Konnektor
    #    über DSP einen Pass an. Er sieht ihn im Katalog (Zugang: alle Mitglieder), die Vertragsregel lässt nur
    #    Elektrofachbetriebe und Planer zu.
    asset = f"produktpass-{paesse[0]['id']}"
    eigen = lauf.schritt("Hersteller (ohne Fachbetriebs-Rolle): Katalog über DSP abrufen", warten,
                         lambda: katalog("hersteller"), 30, 1, "Katalog Hersteller")
    eintrag = next((d for d in eigen if (d.get("@id") or d.get("id")) == asset), None)
    if eintrag is None:
        lauf.pruefe("Vertrag nur für Fachbetriebe: Mitglied ohne diese Rolle bekommt keinen Vertrag", False,
                    f"'{asset}' nicht im Katalog des Herstellers")
    else:
        proben["ohne_fachbetriebsrolle"] = r = ohne_vertrag(lauf, f"Hersteller (Rolle Hersteller) für '{asset}'",
                                                            angebot(eintrag, asset), "hersteller")
        ohne_vertrag_pruefen(lauf, "Vertrag nur für Fachbetriebe: Mitglied ohne diese Rolle bekommt keinen Vertrag", r,
                             "contract.negotiation", "Elektrofachbetrieb")
    # b) Das verborgene Prüfbericht-Angebot (nur Prüfstellen): Der Elektrobetrieb sieht es nicht im Katalog und baut
    #    die Anfrage selbst, mit der Kennung, wie EDC sie bildet, und genau der Regel des Angebots.
    verborgen = {**rolle_ist(["Prüfstelle"]), "@type": "Offer", "assigner": HERSTELLER,
                 "@id": offer_id("vertrag-pruefbericht-brandverhalten", "pruefbericht-brandverhalten"),
                 "target": "pruefbericht-brandverhalten"}
    proben["verborgenes_angebot"] = r = ohne_vertrag(lauf, "Betrieb: verborgenes Prüfbericht-Angebot", verborgen,
                                                     "betrieb")
    ohne_vertrag_pruefen(lauf, "Verborgenes Prüfbericht-Angebot: Anfrage des Elektrobetriebs endet ohne Vertrag", r,
                         "catalog", "Prüfstelle")

    bericht = lauf.schreiben({"abgerufen": ergebnisse, "angebote": [x["id"] for x in angebote],
                              "quellenvergleich": vergleich, "bmecat": bmecat_ergebnis, "negativproben": proben,
                              "richtlinien": richtlinien,
                              "katalog": {k: katalog_ergebnis[k] for k in ("registriert", "gefunden")},
                              "construct_x": {"connector": "constructx-edc", "wallet": "con-x-wallet-sql-vault",
                                              "policy_hub": "policy-hub", "katalog": "registry",
                                              "nachweisformat": NACHWEIS_FORMAT}})
    print(f"Fertig in {bericht['gesamt_sekunden']} s, Prüfungen bestanden: {bericht['alle_pruefungen_bestanden']}")
    return 0 if bericht["alle_pruefungen_bestanden"] else 1


if __name__ == "__main__":
    sys.exit(main())
