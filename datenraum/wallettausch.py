"""Wallet-Tausch: Kann der Elektrobetrieb statt der Construct-X-Wallet den ssi-dim-wallet-stub nutzen?

Der Stub (Construct-X-Fork von eclipse-tractusx/ssi-dim-wallet-stub, aus den Quellen gebaut) läuft als zusätzlicher
Dienst im Testbed (datenraum/start.sh wallettausch). Dieses Skript geht die Schritte, die der Konnektor des
Elektrobetriebs und der des Herstellers mit der Wallet des Betriebs gehen würden, und hält jede Antwort fest:

  1. DID-Dokument des Betriebs aus dem Stub (did:web)
  2. Zugangstoken des Betriebs beim Stub (OAuth, Client-Credentials)
  3. SI-Token für den Hersteller mit Zugriff auf den Construct-X-Mitgliedsnachweis (Stub-STS, „grantAccess“, so ruft
     ihn die STS-Anbindung des Construct-X-Konnektors auf)
  4. Anfrage des Herstellers an den Credential Service des Stubs nach dem Construct-X-Mitgliedsnachweis (DCP
     Presentation Query mit dem Token aus der Wallet des Herstellers, wie sein Konnektor sie stellt)
  5. Gegenprobe ohne die Construct-X-Wallet des Herstellers: eine zweite Identität im selben Stub fragt an, einmal nach
     dem Construct-X-Mitgliedsnachweis, einmal nach dem Typ, den der Stub kennt (Catena-X MembershipCredential):
     Aussteller und Merkmale des gelieferten Nachweises
  6. Ablegen eines Nachweises des Construct-X-Ausstellers im Stub (DCP Storage API)

Ergebnis in <ausgabe>/wallet-tausch.json. Ein Fehlschlag ist hier ein Befund, kein Fehler des Skripts.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

from datenraum.ablauf import HERSTELLER, ISSUER, MEMBERSHIP, SCOPE_MITGLIED, VAULT, VAULT_TOKEN, http, senden

STUB = "http://stub-wallet:8080"
BPN = "BPNL00000003AZQP"                 # Elektrobetrieb im Stub (Stub-Identitäten sind BPN, Catena-X)
BPN_GEGENPROBE = "BPNL00000003AYRE"      # zweite Identität im selben Stub, nur für die Gegenprobe
STS_HERSTELLER = "http://provider-wallet:9292/api/sts/token"
SCOPE_CATENA_X = "org.eclipse.tractusx.vc.type:MembershipCredential:read"


def nutzlast(jwt: str) -> dict:
    teil = jwt.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(teil + "=" * (-len(teil) % 4)))


def formular(url: str, felder: dict, kopf: dict | None = None) -> tuple[int, str]:
    req = urllib.request.Request(url, data=urllib.parse.urlencode(felder).encode(), method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded", **(kopf or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as antwort:
            return antwort.status, antwort.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")


def kurz(text: str, n: int = 300) -> str:
    return " ".join(text.split())[:n]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--ausgabe", type=pathlib.Path, default=pathlib.Path("/nachweis"))
    a = p.parse_args(argv)
    schritte: list[dict] = []

    def merke(name: str, code, ok: bool, wert, gegenprobe: bool = False) -> None:
        schritte.append({"schritt": name, "http": code, "gelungen": ok, "ergebnis": wert, "gegenprobe": gegenprobe})
        print(f"  {'ok ' if ok else 'NEIN'} {name}: HTTP {code}: {str(wert)[:160]}", flush=True)

    # 1. DID-Dokument
    code, inhalt = senden("GET", f"{STUB}/{BPN}/did.json")
    doc = json.loads(inhalt) if code == 200 else {}
    did = doc.get("id")
    cs = next((s.get("serviceEndpoint") for s in doc.get("service", []) if s.get("type") == "CredentialService"), None)
    merke("DID-Dokument des Betriebs aus dem Stub", code, bool(did and cs), {"did": did, "credential_service": cs})

    # 2. Zugangstoken beim Stub
    code, inhalt = formular(f"{STUB}/oauth/token", {"grant_type": "client_credentials", "client_id": BPN,
                                                    "client_secret": "beliebig"})
    zugang = json.loads(inhalt).get("access_token") if code == 200 else None
    merke("Zugangstoken des Betriebs beim Stub (OAuth)", code, bool(zugang),
          "erhalten (Stub prüft das Geheimnis nicht)" if zugang else kurz(inhalt))

    # 3. SI-Token für den Hersteller mit Zugriff auf den Construct-X-Mitgliedsnachweis
    si, innen = None, None
    if zugang:
        code, inhalt = senden("POST", f"{STUB}/api/sts", {"grantAccess": {
            "scope": "read", "credentialTypes": [MEMBERSHIP], "consumerDid": did, "providerDid": HERSTELLER}},
            {"Authorization": f"Bearer {zugang}"})
        inhalt = inhalt.decode(errors="replace")
        si = json.loads(inhalt).get("jwt") if code == 200 else None
        innen = nutzlast(si).get("token") if si else None
        merke("SI-Token des Betriebs für den Hersteller (Construct-X-Mitgliedsnachweis)", code, bool(si),
              {"aussteller": nutzlast(si).get("iss"), "zielgruppe": nutzlast(si).get("aud"),
               "nachweistypen_im_token": nutzlast(innen).get("credentialTypes") if innen else None}
              if si else kurz(inhalt))

    # 4. Anfrage des Herstellers nach dem Construct-X-Mitgliedsnachweis (wie sein Konnektor)
    def anfrage(token: str, scope: str) -> tuple[int, str]:
        c, t = senden("POST", f"{cs.rstrip('/')}/presentations/query", {
            "@context": ["https://w3id.org/dspace-dcp/v1.0/dcp.jsonld"], "@type": "PresentationQueryMessage",
            "scope": [scope]}, {"Authorization": f"Bearer {token}"})
        return c, t.decode(errors="replace")

    def nachweis_lesen(code: int, inhalt: str):
        if code != 200:
            return kurz(inhalt)
        try:
            vp = nutzlast(json.loads(inhalt)["presentation"][0])
            vc = nutzlast(vp["vp"]["verifiableCredential"][0])
            vc = vc.get("vc", vc)
            return {"aussteller": vc.get("issuer"), "typen": vc.get("type"),
                    "merkmale": sorted(vc.get("credentialSubject", {}).keys()),
                    "aussteller_ist_construct_x_aussteller": vc.get("issuer") == ISSUER,
                    "merkmal_rolle_vorhanden": "rolle" in vc.get("credentialSubject", {})}
        except (KeyError, IndexError, ValueError) as e:
            return f"Antwort nicht lesbar: {e}: {kurz(inhalt)}"

    if si and cs:
        geheimnis = http("GET", f"{VAULT}/v1/secret/data/providersecret",
                         kopf={"X-Vault-Token": VAULT_TOKEN})["data"]["data"]["content"]
        code, inhalt = formular(STS_HERSTELLER, {"grant_type": "client_credentials", "client_id": HERSTELLER,
                                                 "client_secret": geheimnis, "audience": did, "token": innen})
        if code == 200:
            code, inhalt = anfrage(json.loads(inhalt)["access_token"], SCOPE_MITGLIED)
        merke("Hersteller (Construct-X-Wallet) fragt den Mitgliedsnachweis beim Stub ab (DCP)", code, code == 200,
              {"scope": SCOPE_MITGLIED, "antwort": nachweis_lesen(code, inhalt)})

        # 5. Gegenprobe: zweite Identität im selben Stub statt der Construct-X-Wallet des Herstellers
        did2 = f"did:web:stub-wallet%3A8080:{BPN_GEGENPROBE}"
        c, t = formular(f"{STUB}/oauth/token", {"grant_type": "client_credentials", "client_id": BPN_GEGENPROBE,
                                                "client_secret": "beliebig"})
        zugang2 = json.loads(t).get("access_token") if c == 200 else None
        for scope, typ in ((SCOPE_MITGLIED, [MEMBERSHIP]), (SCOPE_CATENA_X, ["MembershipCredential"])):
            # SI-Token des Betriebs für die zweite Identität mit Zugriff auf genau diesen Nachweistyp
            c, t = senden("POST", f"{STUB}/api/sts", {"grantAccess": {
                "scope": "read", "credentialTypes": typ, "consumerDid": did, "providerDid": did2}},
                {"Authorization": f"Bearer {zugang}"})
            innen2 = nutzlast(json.loads(t)["jwt"]).get("token") if c == 200 else None
            c, t = senden("POST", f"{STUB}/api/sts", {"signToken": {
                "issuer": did2, "audience": did, "subject": did2, "token": innen2}},
                {"Authorization": f"Bearer {zugang2}"}) if innen2 and zugang2 else (c, t)
            if c == 200:
                c, t = anfrage(json.loads(t)["jwt"], scope)
            else:
                t = t.decode(errors="replace") if isinstance(t, bytes) else t
            merke(f"Gegenprobe Stub↔Stub: {typ[0].rsplit('/', 1)[-1]} mit Scope {scope.split(':')[0]}…", c, c == 200,
                  {"scope": scope, "antwort": nachweis_lesen(c, t)}, gegenprobe=True)

    # 6. Nachweis des Construct-X-Ausstellers im Stub ablegen (DCP Storage API des Credential Service)
    if cs:
        code, inhalt = senden("POST", f"{cs.rstrip('/')}/credentials", {
            "@context": ["https://w3id.org/dspace-dcp/v1.0/dcp.jsonld"], "@type": "CredentialMessage",
            "credentials": [], "issuerPid": "probe", "holderPid": "probe", "status": "ISSUED"})
        merke("Construct-X-Aussteller legt einen Nachweis im Stub ab (DCP Storage API)", code, code in (200, 201, 204),
              kurz(inhalt.decode(errors="replace")))

    gelungen = {s["schritt"]: s["gelungen"] for s in schritte if not s["gegenprobe"]}
    bericht = {
        "erzeugt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "wallet": "ssi-dim-wallet-stub (project-construct-x, Fork von eclipse-tractusx) ec77273, Laufzeit in-memory",
        "seite": "Elektrobetrieb (statt Construct-X-Wallet)",
        "schritte": schritte,
        "mitgliedsnachweis_und_vertrag_moeglich": all(gelungen.values()),
    }
    a.ausgabe.mkdir(parents=True, exist_ok=True)
    (a.ausgabe / "wallet-tausch.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=2))
    bericht["schritte_gelungen"] = f"{sum(gelungen.values())} von {len(gelungen)}"
    (a.ausgabe / "wallet-tausch.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=2))
    print(f"{sum(gelungen.values())} von {len(gelungen)} Schritten für den Tausch gelungen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
