# Produktpass im Datenraum

**Ein Hersteller macht aus den Stammdaten seiner bestehenden Plattform digitale Produktpässe für Bauprodukte, prüft sie
automatisch und teilt sie über einen Datenraum nur mit den Betrieben, die sie sehen dürfen. Das läuft heute, auf den
offenen Komponenten von [Construct-X](https://github.com/project-construct-x).**

![Rundgang in fünf Szenen: Übersicht des Herstellers mit vier geprüften und einem gesperrten Pass, ein Pass mit Brandverhalten, CO₂-Fußabdruck und Leistungserklärung, vier Prüfungen und vier Teilmodelle nach IDTA, der gesperrte Pass mit den SHACL-Meldungen, der Ablauf im Datenraum mit allen Prüfungen und den angekommenen Pässen](medien/rundgang.gif)

Rundgang, 66 s, ohne Ton, aufgenommen am 08.12.2026: [MP4 herunterladen](medien/rundgang.mp4) (2,4 MB).

<details><summary>Untertitel als Text</summary>

1. Aus der Bestandsdatenbank: fünf Artikel, vier Pässe angeboten. *(Beispieldaten, erfunden. Gelesen, gewandelt und
   geprüft in Sekunden.)*
2. Ein Pass: Brandverhalten, CO₂-Fußabdruck, Leistungserklärung. *(Kabel als Bauprodukt nach EN 50575.)*
3. Vier Prüfungen, dann vier Teilmodelle nach IDTA. *(AAS-Metamodell, IDTA-Pflichtangaben, Construct-X-SHACL, Regeln
   nach EN 13501-6 und EN 50575.)*
4. Ein eingespielter Fehler bleibt gesperrt. *(Simuliert: Klasse Eca mit Zusatzklasse und falschem Bewertungssystem.)*
5. Im Datenraum: Vertrag und Abruf über Construct-X-Konnektoren. *(did:web, Mitgliedsnachweis mit Rolle, DSP-Vertrag,
   Data Plane. Den Prüfbericht sieht der Betrieb nicht.)*

</details>

| | |
|---|---|
| ![Übersicht des Herstellers: 5 Artikel gelesen, 4 Pässe geprüft und angeboten, 1 gesperrt](medien/1-uebersicht.jpg) | ![Ein Pass mit Brandverhalten, CO₂-Fußabdruck und Leistungserklärung](medien/2-pass.jpg) |
| ![Vier Prüfungen bestanden, Verwaltungsschale mit vier Teilmodellen](medien/3-pruefungen.jpg) | ![Gesperrter Pass: die SHACL-Regeln nennen beide eingespielten Fehler](medien/4-gesperrt.jpg) |

## Was Sie brauchen → läuft hier schon

Gemessen am 08.12.2026, Ergebnisdateien in [`nachweis/2026-12-08/`](nachweis/2026-12-08/). Alle Hersteller- und
Produktdaten sind **erfundene Beispieldaten**.

| Was Sie brauchen | Läuft hier schon | Gemessen |
|---|---|---|
| Produktpass aus den vorhandenen Daten, ohne Abtippen | Liest die Bestandsdatenbank (MySQL/MariaDB) und baut je Produkt eine **Verwaltungsschale (AAS)** mit vier Teilmodellen: DPP-Metadaten nach **IDTA 02099-1** (stützt sich auf EN 18223), Typenschild **IDTA 02006-3-0**, CO₂-Fußabdruck **IDTA 02023-1-0** (EN 15804, A1–A3) und Leistungserklärung | 5 Artikel gelesen, 4 Teilmodelle je Pass |
| Nur geprüfte Daten verlassen das Haus | Prüft jeden Pass gegen das AAS-Metamodell, die Pflichtangaben der IDTA-Vorlagen, die **SHACL-Regeln der Construct-X-Kernontologien** und fachliche Regeln für Kabel (EN 13501-6, EN 50575) | 4 freigegeben, 1 gesperrt (Fehler mit Absicht eingespielt) |
| Datenraum mit souveränen Konnektoren | **Construct-X-Konnektor (Eclipse Dataspace Components) und Construct-X-Wallet, aus den öffentlichen Quellen gebaut**; did:web, Mitgliedsnachweis als Verifiable Credential, Vertrag über das Dataspace Protocol, Abruf über die Data Plane | 4 von 4 Pässen unverändert angekommen (SHA-256), ganzer Ablauf 30,6 s |
| Nutzungsbedingungen, die wirklich gelten | Rollen im Mitgliedsnachweis, ausgewertet von der ABAC-Erweiterung des Construct-X-Konnektors: Katalog und Vertrag nur für berechtigte Rollen | Prüfbericht für den Elektrobetrieb unsichtbar; Verträge nur für Fachbetriebe |
| Gaia-X-konforme Beschreibung des Angebots | Selbstbeschreibung (Teilnehmer, Dienstangebot, Ressource), geprüft gegen die **offiziellen Gaia-X-Formen** (Ontologie 2.5.0) | 0 Meldungen |
| Betrieb, Tests und Auslieferung | Docker Compose für den ganzen Datenraum, **Helm-Chart** für den Dienst, CI mit Tests, Geheimnis- und Schwachstellen-Scan und einem Probelauf auf Kubernetes | alle 11 Dienste in 18 s gestartet; 11 Tests grün |

## Was Sie heute schon prüfen können

- **Ergebnis lesen (eine Minute):** [`nachweis/2026-12-08/ablauf.json`](nachweis/2026-12-08/ablauf.json) zeigt jeden der
  49 Schritte mit Dauer und die 8 Prüfungen; ein abgerufener Pass liegt in
  [`nachweis/2026-12-08/abgerufen/`](nachweis/2026-12-08/abgerufen/).
- **Gaia-X prüfen:** [`gaia-x-selbstbeschreibung.jsonld`](nachweis/2026-12-08/gaia-x-selbstbeschreibung.jsonld) und das
  Prüfergebnis [`gaia-x-pruefung.json`](nachweis/2026-12-08/gaia-x-pruefung.json).
- **Selbst laufen lassen:** siehe [Technik](#technik-für-die-it). Drei Befehle, etwa 8 Minuten beim ersten Mal (der Bau
  von Konnektor und Wallet dauert am längsten), danach 18 s Start und 31 s Ablauf.

## Wie der Ablauf aussieht

```mermaid
flowchart LR
  subgraph Hersteller
    DB[(Bestandsdatenbank<br/>MySQL/MariaDB)] --> W[Produktpass-Dienst<br/>AAS + RDF + Prüfung]
    W -->|nur geprüfte Pässe| CP[Construct-X-Konnektor<br/>Control und Data Plane]
    WH[Wallet<br/>did:web]
  end
  subgraph Elektrobetrieb
    CC[Construct-X-Konnektor] --> V[Pass gegengeprüft]
    WB[Wallet<br/>did:web]
  end
  I[Aussteller-Wallet] -->|Mitgliedsnachweis mit Rolle| WH
  I -->|Mitgliedsnachweis mit Rolle| WB
  CC -->|Katalog, Vertrag (DSP)| CP
  CP -->|Abruf über Data Plane| CC
```

1. Der **Aussteller** gibt Hersteller und Elektrobetrieb je einen Mitgliedsnachweis mit ihrer Rolle.
2. Der **Hersteller** wandelt seine Stammdaten in Produktpässe, prüft sie und bietet nur die geprüften im Datenraum an,
   mit Regeln: sehen dürfen alle Mitglieder, einen Vertrag bekommen Fachbetriebe und Planer, den Prüfbericht nur Prüfstellen.
3. Der **Elektrobetrieb** fragt den Katalog ab, schließt je Pass einen Vertrag und holt ihn über die Data Plane.
   Den Prüfbericht sieht er gar nicht erst.

## Was der Prototyp noch nicht ist

- **Beispieldaten:** Hersteller, Anschrift, Nummern und CO₂-Werte sind erfunden. Ein Artikel enthält mit Absicht einen
  Fehler (Klasse Eca mit Zusatzklasse und falschem Bewertungssystem), damit man sieht, dass die Prüfung ihn sperrt.
- **Nachweise aus dem Testbed:** Die Rollen stellt die Entwickler-Bestätigung des Construct-X-Testbeds aus („dev“), keine
  echte Prüf- oder Zertifizierungsstelle. Gaia-X: Die Form ist gegen die offiziellen Regeln geprüft; eine Bestätigung
  durch einen Gaia-X-Compliance-Dienst braucht ein echtes Zertifikat und fehlt hier.
- **Normen:** DIN EN 18216 bis 18222 lagen nicht vor (kostenpflichtig). Die DPP-Metadaten folgen der IDTA-Vorlage
  02099-1, die sich auf EN 18223 stützt. Das Teilmodell „Leistungserklärung“ ist ein eigener Entwurf, keine IDTA-Vorlage.
- **Noch nicht eingebunden:** Policy Hub, Federated Catalogue und Wallet-Lösungen wie Walt.id aus dem Construct-X-Umfeld;
  die Bestandsplattform ist hier nur ihre Datenbank. Ein Auftrag ergänzt genau diese Anbindungen.
- Die Images von Konnektor und Wallet liegen bei Construct-X in einer geschlossenen Registry; dieser Prototyp baut sie
  darum aus den öffentlichen Quellen in festen Ständen.

## Kontakt

[panoherbe.com](https://www.panoherbe.com)

---

## Technik für die IT

### Selbst laufen lassen

Voraussetzungen: Docker mit Compose, etwa 8 GB freier Arbeitsspeicher, Internet für den ersten Bau.

```bash
bau/upstream-bauen.sh          # holt Construct-X-Quellen in festen Ständen, baut Konnektor und Wallet (ca. 6 min)
datenraum/start.sh             # startet Testbed, Bestandsdatenbank und Produktpass-Dienst (ca. 18 s)
datenraum/start.sh ablauf      # ganzer Ablauf, Ergebnis in nachweis/<Datum>/ (ca. 31 s)
datenraum/start.sh stopp       # alles beenden und Daten löschen
```

Die Oberfläche des Herstellers: <http://127.0.0.1:8099/> (Pässe und Prüfungen), `/pass/<id>` (ein Pass), `/ablauf`
(letzter Ablauf), `/api/docs` (Schnittstelle). Nach außen ist nur diese Oberfläche geöffnet, und nur auf 127.0.0.1;
alle Construct-X-Dienste sprechen nur im Docker-Netz miteinander.

### Feste Stände

| Teil | Stand | Lizenz |
|---|---|---|
| Construct-X-Konnektor `constructx-edc` (Control und Data Plane, PostgreSQL, HashiCorp Vault) | `79dc21c` (26.11.2026) | Apache-2.0 |
| Construct-X-Wallet `wallet`, Startprogramm `con-x-wallet` (EDC Identity Hub, Aussteller) | `05e064d` (26.11.2026) | Apache-2.0 |
| Testbed `script-collection/docker/local-testbed` | `551098b` | Apache-2.0 |
| Construct-X-Kernontologien mit SHACL-Regeln und Referenzdaten | `8bc84b6` | Apache-2.0 / CC BY 4.0 |
| IDTA-Teilmodellvorlagen (in [`vorlagen/idta/`](vorlagen/idta/HERKUNFT.md)) | 02099-1 1.0.2, 02006-3-0 3.0.3, 02023-1-0 1.0.3, 02002-1-0 1.0.4 | CC BY 4.0 |
| Gaia-X-Ontologie mit SHACL-Formen (`@gaia-x/ontology`, beim Bau geholt, Prüfsumme) | 2.5.0 | EPL-2.0 |
| Python-Abhängigkeiten | [`requirements.txt`](requirements.txt) (fest aufgelöst) | je Paket |

Hinweis beim Bauen: `wallet` auf `develop` kompilierte am 07.12.2026 nach dem Wechsel auf EDC 1.0-SNAPSHOT nicht
(`featureKey()` unbekannt); darum der Stand `05e064d` (EDC 0.18.2, passend zum Konnektor). Die Superuser-Erweiterung der
Wallet ist ein Git-Submodul; das Bau-Skript holt es mit.

### Aufbau

| Ordner | Inhalt |
|---|---|
| [`wandler/`](wandler/) | Stammdaten lesen, IDTA-Vorlagen füllen (Kennungen immer aus der Vorlage), RDF nach Construct-X, Prüfungen, Gaia-X |
| [`formen/produktpass.ttl`](formen/produktpass.ttl) | eigene SHACL-Regeln für Bauprodukte (Brandverhalten, Zusatzklassen, Bewertungssystem) |
| [`dienst/`](dienst/) | Produktpass-Dienst (FastAPI): AAS-Abruf für die Data Plane, RDF, Gaia-X, Oberfläche |
| [`datenraum/`](datenraum/) | Compose-Ergänzung zum Construct-X-Testbed, Ablauf als Skript (nur Standardbibliothek) |
| [`deploy/helm/`](deploy/helm/produktpass-dienst/) | Helm-Chart (nicht-root, nur lesbares Dateisystem, NetworkPolicy), [`deploy/kind-probe.sh`](deploy/kind-probe.sh) |
| [`tests/`](tests/) | Wandler, Vorlagen-Semantik, eingespielte Fehler je Regel, Gaia-X-Konformität |
| [`nachweis/`](nachweis/) | Ergebnisdateien der Messläufe |

### Lizenz

Apache-2.0 (siehe [`LICENSE`](LICENSE)). Die IDTA-Vorlagen in `vorlagen/idta/` stehen unter CC BY 4.0 (Herkunft dort).
