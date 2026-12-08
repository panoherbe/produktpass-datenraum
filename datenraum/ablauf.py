"""Der ganze Ablauf im Construct-X-Datenraum, Schritt für Schritt und gemessen.

Rollen (alle im lokalen Testbed von Construct-X, gebaut aus den öffentlichen Quellen):
  * Aussteller (Issuer-Wallet): stellt Mitgliedsnachweise aus (Verifiable Credential, Typ MembershipCredential).
  * Hersteller (Provider: Wallet + Konnektor): bietet Produktpässe als Datenangebot an.
  * Elektrobetrieb (Consumer: Wallet + Konnektor): findet die Angebote, schließt einen Vertrag, ruft den Pass ab.

Was gemessen wird, landet in <ausgabe>/ablauf.json: jeder Schritt mit Dauer und Ergebnis, dazu die Prüfungen
(sieht der Betrieb nur, was er sehen darf? kommt der Pass unverändert an?). Die Schritte folgen der
Bruno-Sammlung des Testbeds (script-collection/bruno/local-testbed); die Endpunkte sind dieselben.

Nur Standardbibliothek: läuft in jedem Python-3.11+-Container im Netz des Testbeds.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ISSUER = "did:web:local-issuer-wallet:con-x-issuer"
BETRIEB = "did:web:consumer-wallet:user:consumer"      # Elektrobetrieb (Consumer)
HERSTELLER = "did:web:provider-wallet:user:provider"   # Hersteller (Provider)
SUPERUSER = "YWRtaW4.adminKey"                          # Superuser-Schlüssel des Testbeds (docker-compose.yaml)
VAULT, VAULT_TOKEN = "http://shared-vault:8200", "vaultsecret0123456789"
MEMBERSHIP = "https://w3id.org/constructx/credentials/v0.1/MembershipCredential"
ROLLE = MEMBERSHIP + ".credentialSubject.rolle"         # Merkmal im Nachweis, das die Richtlinien prüfen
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


def http(methode: str, url: str, body=None, kopf: dict | None = None, roh: bool = False, erwartet=(200, 201, 204)):
    daten = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=daten, method=methode)
    req.add_header("Accept", "application/json")
    if daten is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (kopf or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=30) as antwort:
            inhalt = antwort.read()
            status = antwort.status
    except urllib.error.HTTPError as e:
        inhalt, status = e.read(), e.code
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
        "rules": [], "format": "VC1_0_JWT", "validity": 15552000}, kopf)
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
                 {"issuerDid": ISSUER, "credentials": [{"format": "VC1_0_JWT", "type": MEMBERSHIP, "id": "mitglied-1"}]},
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


def angebot_anlegen(lauf: Lauf, angebote: list[dict]) -> None:
    url, key = MGMT["hersteller"]
    kopf = {"x-api-key": key}
    richtlinien = {
        "mitglieder": rolle_ist(["Elektrofachbetrieb", "Planer", "Hersteller", "Prüfstelle"]),
        "fachbetriebe": rolle_ist(["Elektrofachbetrieb", "Planer"]),
        "pruefstellen": rolle_ist(["Prüfstelle"]),
    }
    for name, regel in richtlinien.items():
        lauf.schritt(f"Hersteller: Richtlinie '{name}' anlegen", http, "POST", f"{url}/v3/policydefinitions",
                     {"@context": EDC, "@id": name, "policy": regel}, kopf)
    for a in angebote:
        lauf.schritt(f"Hersteller: Datenangebot '{a['id']}' anlegen", http, "POST", f"{url}/v3/assets", {
            "@context": EDC, "@id": a["id"],
            "properties": {"name": a["name"], "contenttype": a.get("typ", "application/json"),
                           "description": a.get("beschreibung", "")},
            "dataAddress": {"type": "HttpData", "baseUrl": a["url"], "proxyPath": "true",
                            "proxyQueryParams": "true"}}, kopf)
        lauf.schritt(f"Hersteller: Vertragsangebot für '{a['id']}'", http, "POST", f"{url}/v3/contractdefinitions", {
            "@context": EDC, "@id": f"vertrag-{a['id']}", "accessPolicyId": a["zugang"],
            "contractPolicyId": a["vertrag"],
            "assetsSelector": [{"operandLeft": "https://w3id.org/edc/v0.0.1/ns/id", "operator": "=",
                                "operandRight": a["id"]}]}, kopf)


# ---- Abruf durch den Elektrobetrieb --------------------------------------------------------------------------

def katalog() -> list[dict]:
    url, key = MGMT["betrieb"]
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


def verhandeln(offer: dict) -> str:
    url, key = MGMT["betrieb"]
    antwort = http("POST", f"{url}/v3/contractnegotiations", {
        "@context": EDC, "@type": "ContractRequest", "counterPartyAddress": DSP, "connectorId": HERSTELLER,
        "protocol": PROTOKOLL, "policy": offer}, {"x-api-key": key})
    return antwort["@id"]


def verhandlung(nid: str) -> dict:
    url, key = MGMT["betrieb"]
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


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--ausgabe", type=pathlib.Path, default=pathlib.Path("nachweis/lauf"))
    p.add_argument("--dienst", default="http://produktpass-dienst:8000", help="Produktpass-Dienst im Testnetz")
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

    # 2. Angebote des Herstellers: Produktpässe aus dem Produktpass-Dienst, Prüfbericht nur für Prüfstellen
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
                 "zugang": "mitglieder", "vertrag": "fachbetriebe"} for x in paesse]
    angebote.append({"id": "pruefbericht-brandverhalten", "name": "Prüfbericht Brandverhalten (nur Prüfstellen)",
                     "url": f"{a.dienst}/api/pruefbericht", "zugang": "pruefstellen", "vertrag": "pruefstellen"})
    angebot_anlegen(lauf, angebote)

    # 3. Elektrobetrieb: Katalog, Vertrag, Abruf, Gegenprüfung
    sichtbar = {d.get("@id") or d.get("id") for d in lauf.schritt("Betrieb: Katalog des Herstellers abrufen (DSP)",
                                                                  warten, katalog, 30, 1, "Katalog")}
    erwartet = {x["id"] for x in angebote if x["zugang"] == "mitglieder"}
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

    bericht = lauf.schreiben({"abgerufen": ergebnisse, "angebote": [x["id"] for x in angebote],
                              "construct_x": {"connector": "constructx-edc", "wallet": "con-x-wallet-sql-vault"}})
    print(f"Fertig in {bericht['gesamt_sekunden']} s, Prüfungen bestanden: {bericht['alle_pruefungen_bestanden']}")
    return 0 if bericht["alle_pruefungen_bestanden"] else 1


if __name__ == "__main__":
    sys.exit(main())
