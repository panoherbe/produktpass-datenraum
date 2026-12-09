# Produktpass im Datenraum

**Ein Hersteller macht aus den Stammdaten seiner bestehenden Plattform digitale Produktpässe für Bauprodukte, prüft sie
automatisch und teilt sie über einen Datenraum nur mit den Betrieben, die sie sehen dürfen. Das läuft heute, auf den
offenen Komponenten von [Construct-X](https://github.com/project-construct-x).**

**[▶ Rundgang ansehen (66 s)](https://www.panoherbe.com/projekte#produktpass-datenraum)** · gemessen am 09.12.2026 mit erfundenen Beispieldaten:
**4 von 4** freigegebenen Pässen per Vertrag unverändert angekommen · **15 von 15** Prüfungen bestanden ·
**0 Meldungen** bei der Gaia-X-Prüfung

![Rundgang in fünf Szenen: Übersicht des Herstellers mit vier geprüften und einem gesperrten Pass, ein Pass mit Brandverhalten, CO₂-Fußabdruck und Leistungserklärung, vier Prüfungen und vier Teilmodelle nach IDTA, der gesperrte Pass mit den SHACL-Meldungen, der Ablauf im Datenraum mit allen Prüfungen und den angekommenen Pässen](medien/rundgang.gif)

Rundgang, 66 s, ohne Ton, aufgenommen am 09.12.2026 auf dem Messlauf dieses Tages: [MP4 herunterladen](medien/rundgang.mp4) (2,5 MB).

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

**Kurz:** Jede Anforderung hat hier einen laufenden Teil und eine gemessene Zahl; wo etwas noch fehlt, steht es dabei.

Gemessen am 09.12.2026 auf dem Code-Stand `1246cf6` (Version 0.2.0), Ergebnisdateien in
[`nachweis/2026-12-09/`](nachweis/2026-12-09/). Alle Hersteller- und Produktdaten sind **erfundene Beispieldaten**.
Zeiten sind obere Grenzen: Der Messrechner war zeitweise von anderen Aufgaben belastet.

| Was Sie brauchen | Läuft hier schon | Gemessen |
|---|---|---|
| Anbindung an Ihre Bestandsplattform (PHP/Java/MySQL) | **REST-Adapter in PHP 8.4** (PDO MySQL, nur lesender Datenbankbenutzer): `GET /api/artikel` und `GET /api/artikel/{artikelnummer}`. Der Produktpass-Dienst liest darüber; wahlweise direkt aus der Datenbank | über den Adapter Feld für Feld dieselben Stammdaten wie direkt aus der Datenbank: 144 von 144 Feldern (5 Artikel, 1 Hersteller) |
| Produktpass aus den vorhandenen Daten, ohne Abtippen | Liest die Stammdaten der Bestandsplattform (MySQL/MariaDB) und baut je Produkt eine **Verwaltungsschale (AAS)** mit vier Teilmodellen: DPP-Metadaten nach **IDTA 02099-1** (stützt sich auf EN 18223), Typenschild **IDTA 02006-3-0**, CO₂-Fußabdruck **IDTA 02023-1-0** (EN 15804, A1–A3) und Leistungserklärung | 5 Artikel gelesen, 4 Teilmodelle je Pass |
| Nur geprüfte Daten verlassen das Haus | Prüft jeden Pass gegen das AAS-Metamodell, die Pflichtangaben der IDTA-Vorlagen, die **SHACL-Regeln der Construct-X-Kernontologien** und fachliche Regeln für Kabel (EN 13501-6, EN 50575). Dazu sperrt der Konnektor selbst: eine **eigene EDC-Erweiterung (Java)** nimmt nur Datenangebote mit Prüfstatus „freigegeben“ an, auch wenn jemand am Dienst vorbei anbietet | 4 freigegeben, 1 gesperrt (Fehler mit Absicht eingespielt); der gesperrte Pass, am Dienst vorbei angeboten: vom Konnektor abgewiesen (HTTP 400) |
| Datenraum mit souveränen Konnektoren | **Construct-X-Konnektor (Eclipse Dataspace Components) und Construct-X-Wallet, aus den öffentlichen Quellen gebaut**; did:web, Mitgliedsnachweis als Verifiable Credential, Vertrag über das Dataspace Protocol, Abruf über die Data Plane | 4 von 4 Pässen unverändert angekommen (SHA-256), ganzer Ablauf mit 72 Schritten in unter 40 s |
| Nutzungsbedingungen, die wirklich gelten | Rollen im Mitgliedsnachweis (VC 2.0), ausgewertet von der ABAC-Erweiterung des Construct-X-Konnektors: Katalog und Vertrag nur für berechtigte Rollen | Prüfbericht für den Elektrobetrieb unsichtbar; Vertrag nur für Fachbetriebe: ein Mitglied ohne diese Rolle und eine Anfrage auf das verborgene Angebot enden ohne Vertrag |
| Richtlinien an einer Stelle pflegen | **Construct-X Policy Hub**: Zugang und Vertrag als Richtlinien mit Klartext angelegt, als ODRL abgerufen und so in den Konnektor übernommen; der Ablauf vergleicht danach Policy Hub und Konnektor | 4 von 4 Richtlinien mit denselben Bedingungen im Konnektor; die zwei Zugangsrichtlinien mit Aktion `odrl:use` statt der Catena-X-Aktion `access`, die der Konnektor ablehnt (HTTP 400); die Gegenproben enden ohne Vertrag |
| Angebote im Katalog finden | **Construct-X-Katalog** (registry) im Testbed, Anmeldung über DCP mit dem Mitgliedsnachweis aus der eigenen Wallet | Ohne Nachweis: abgewiesen (HTTP 401). Mit Nachweis: Token und Nachweis kommen an, der Katalog liest den Nachweis der Wallet noch nicht; **Registrieren und Suchen noch nicht gezeigt** (siehe unten) |
| Zusammenspiel nach dem Dataspace Protocol | **Eclipse Dataspace TCK** v1.0.3 gegen den Konnektor des Herstellers | **9 von 65** Tests bestanden: Metadaten 1 von 1, Katalog 2 von 3, Vertragsverhandlung mit dem Konnektor als Anbieter 6 von 15. Nicht bestanden, je Test mit Grund: Katalogantwort weicht vom DSP-Schema ab (1), kein eigenes Angebot des Konnektors (9), Übertragung ohne vorab angelegte Vereinbarung (15), Konnektor als Verbraucher ohne Auslöse-Endpunkt (31) |
| Gaia-X-konforme Beschreibung des Angebots | Selbstbeschreibung (Teilnehmer, Dienstangebot, Ressource), geprüft gegen die **offiziellen Gaia-X-Formen** (Ontologie 2.5.0) | 0 Meldungen |
| Betrieb, Tests und Auslieferung | Docker Compose für den ganzen Datenraum, **Helm-Chart** für den Dienst, CI mit Tests (Python, PHP, Java), Geheimnis- und Schwachstellen-Scan, Probelauf auf Kubernetes; **SBOM und Herkunftsnachweis** (keyless signiert), Releases mit [CHANGELOG](CHANGELOG.md) | 16 Container in unter 35 s gestartet; 20 Python-, 3 Integrations-, 4 PHPUnit- und 4 JUnit-Tests grün; alle CI-Jobs grün; Release 0.2.0 mit SBOM und signiertem Herkunftsnachweis |
| Bedienbar für alle | Oberfläche ohne Skripte und Fremdschriften; **axe** prüft jede Seite gegen WCAG 2.2 A/AA, in der CI bei jedem Push | 0 Verstöße auf 7 Seiten (Übersicht, Ablauf, alle 5 Pässe); einen Farbkontrast auf der Übersicht meldet axe zum Prüfen von Hand |

## In zwei Minuten selbst prüfen

**Kurz:** Ergebnisdateien lesen oder den ganzen Datenraum mit wenigen Befehlen selbst starten.

- **Ergebnis lesen (eine Minute):** [`nachweis/2026-12-09/ablauf.json`](nachweis/2026-12-09/ablauf.json) zeigt jeden der
  72 Schritte mit Dauer und die 15 Prüfungen, darunter vier Gegenproben (gesperrter Pass, Mitglied ohne
  Fachbetriebs-Rolle, verborgenes Angebot, Katalog ohne Mitgliedsnachweis) mit dem Grund, den Konnektor oder Katalog
  nennen; dazu die Richtlinien aus dem Policy Hub im Vergleich mit dem Konnektor. Ein abgerufener Pass liegt in
  [`abgerufen/`](nachweis/2026-12-09/abgerufen/), alle Pässe mit ihren Prüfergebnissen in
  [`paesse.json`](nachweis/2026-12-09/paesse.json), die Tests in [`tests.txt`](nachweis/2026-12-09/tests.txt).
- **Katalog:** [`katalog.json`](nachweis/2026-12-09/katalog.json) und [`katalog-log.txt`](nachweis/2026-12-09/katalog-log.txt)
  (was der Katalog bei der Anmeldung geprüft hat und woran er scheitert).
- **Dataspace Protocol TCK:** [`dsp-tck.json`](nachweis/2026-12-09/dsp-tck.json) je Test und Testgruppe mit dem Grund
  jedes Fehlschlags, die Ausgabe des TCK in [`dsp-tck.log`](nachweis/2026-12-09/dsp-tck.log).
- **Barrierefreiheit:** [`barrierefreiheit.json`](nachweis/2026-12-09/barrierefreiheit.json) (axe, jede Seite).
- **Gaia-X prüfen:** [`gaia-x-selbstbeschreibung.jsonld`](nachweis/2026-12-09/gaia-x-selbstbeschreibung.jsonld) und das
  Prüfergebnis [`gaia-x-pruefung.json`](nachweis/2026-12-09/gaia-x-pruefung.json).
- **Lieferkette:** SBOM, Image-Archiv und signierter Herkunftsnachweis am
  [Release v0.2.0](https://github.com/panoherbe/produktpass-datenraum/releases/tag/v0.2.0), Prüfbefehl unter
  [Auslieferung prüfen](#auslieferung-prüfen).
- **Selbst laufen lassen:** siehe [Technik](#technik-für-die-it). Beim ersten Mal dauert der Bau aller Teile aus den
  Quellen einige Minuten, danach unter 35 s Start, unter 40 s Ablauf und etwa 3 min TCK.

## Wie der Ablauf aussieht

**Kurz:** Nur geprüfte Pässe gehen in den Datenraum, und nur berechtigte Betriebe bekommen einen Vertrag.

```mermaid
flowchart LR
  subgraph Hersteller
    DB[(Bestandsdatenbank<br/>MySQL/MariaDB)] -->|nur lesend| A[REST-Adapter<br/>PHP 8.4]
    A --> W[Produktpass-Dienst<br/>AAS + RDF + Prüfung]
    W -->|nur geprüfte Pässe| CP[Construct-X-Konnektor<br/>mit Erweiterung: nur freigegebene Angebote]
    PH[Policy Hub<br/>Richtlinien als ODRL] -->|Zugang, Vertrag| CP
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
  K[(Construct-X-Katalog<br/>Anmeldung über DCP)] -.->|holt Mitgliedsnachweis| WH
```

1. Der **Aussteller** gibt Hersteller und Elektrobetrieb je einen Mitgliedsnachweis mit ihrer Rolle.
2. Der **Hersteller** liest seine Stammdaten über den PHP-Adapter seiner Plattform, wandelt sie in Produktpässe, prüft
   sie und bietet nur die geprüften im Datenraum an, mit Regeln aus dem **Policy Hub**: sehen dürfen alle Mitglieder,
   einen Vertrag bekommen Fachbetriebe und Planer, den Prüfbericht nur Prüfstellen. Sein Konnektor nimmt ein Angebot
   ohne Freigabe gar nicht erst an. Seine Gaia-X-Selbstbeschreibung meldet er beim **Construct-X-Katalog** an; der
   Katalog prüft dafür seinen Mitgliedsnachweis über DCP (Stand und Grenze unten).
3. Der **Elektrobetrieb** fragt den Angebotskatalog des Hersteller-Konnektors ab (DSP), schließt je Pass einen Vertrag
   und holt ihn über die Data Plane.
   Den Prüfbericht sieht er gar nicht erst, und eine selbst gebaute Anfrage darauf endet ohne Vertrag; ebenso die
   Anfrage eines Mitglieds ohne Fachbetriebs-Rolle.

## Was der Prototyp noch nicht ist

**Kurz:** Die Daten sind erfunden und einige Bausteine fehlen noch; das steht hier offen.

- **Beispieldaten:** Hersteller, Anschrift, Nummern und CO₂-Werte sind erfunden. Ein Artikel enthält mit Absicht einen
  Fehler (Klasse Eca mit Zusatzklasse und falschem Bewertungssystem), damit man sieht, dass die Prüfung ihn sperrt.
- **Nachweise aus dem Testbed:** Die Rollen stellt die Entwickler-Bestätigung des Construct-X-Testbeds aus („dev“), keine
  echte Prüf- oder Zertifizierungsstelle. Gaia-X: Die Form ist gegen die offiziellen Regeln geprüft; eine Bestätigung
  durch einen Gaia-X-Compliance-Dienst braucht ein echtes Zertifikat und fehlt hier.
- **Normen:** DIN EN 18216 bis 18222 lagen nicht vor (kostenpflichtig). Die DPP-Metadaten folgen der IDTA-Vorlage
  02099-1, die sich auf EN 18223 stützt. Das Teilmodell „Leistungserklärung“ ist ein eigener Entwurf, keine IDTA-Vorlage.
- **Katalog: Registrieren und Suchen noch nicht gezeigt.** Der Construct-X-Katalog (registry, Stand 09.12.2026) läuft
  im Testbed, nimmt das DCP-Token aus der Construct-X-Wallet an und holt den Mitgliedsnachweis aus ihr; dann lehnt er
  den Nachweis ab, weil er ein VC-2.0-JWT nur am Kopf `typ` erkennt, den die Wallet nicht setzt. Acht weitere
  Abweichungen zwischen Katalog und Wallet sind im Testbed überbrückt ([`bau/katalog-testbed.patch`](bau/katalog-testbed.patch),
  jede hinter einem Schalter). Ohne Mitgliedsnachweis lässt der Katalog niemanden herein.
- **Policy Hub:** Zugangsrichtlinien tragen dort die Catena-X-Aktion `access`, die der Construct-X-Konnektor ablehnt;
  der Ablauf setzt dann nur die Aktion auf `odrl:use`, die Bedingungen übernimmt er unverändert.
- **Austauschbarkeit der Wallet** (etwa `ssi-dim-wallet-stub` statt Construct-X-Wallet) ist nicht gezeigt.
- **Dataspace Protocol TCK: 9 von 65 Tests bestehen.** Der Rest scheitert an vier Stellen: Die Katalogantwort des
  Konnektors weicht vom DSP-Schema ab (einzelne Werte statt Listen), er schickt als Anbieter kein eigenes Angebot, die
  Übertragungstests setzen Vereinbarungen mit festen Kennungen voraus, die sich nur über die Datenbank des Konnektors
  anlegen ließen, und für die Tests mit dem Konnektor als Verbraucher fehlt ein Auslöse-Endpunkt (eine eigene
  Erweiterung). Die ersten beiden sind Verhalten des Konnektors selbst (Stand `79dc21c`), die letzten beiden
  Vorbereitung, die hier fehlt.
- **Bestandsplattform:** Sie ist hier ihre Datenbank mit einem kleinen PHP-Adapter; Quellcode und Datenmodell der echten
  Plattform lagen nicht vor, ihr Adapter wird an deren Tabellen angepasst. Der Adapter läuft im eingebauten
  PHP-Webserver; in einer Plattform liefen dieselben Dateien unter Apache oder PHP-FPM. Ein Auftrag ergänzt genau diese
  Anbindungen.
- **Gegenproben im Testbed:** Das Testbed hat zwei Konnektoren. Das „Mitglied ohne Fachbetriebs-Rolle“ ist darum der
  Hersteller selbst, der beim eigenen Konnektor über das Dataspace Protocol anfragt; einen dritten Teilnehmer gibt es
  nicht. Die Erweiterung prüft den Prüfstatus, den der Hersteller am Angebot setzt (hier aus dem Prüfergebnis des
  Dienstes); eine Signatur des Prüfergebnisses fehlt noch.
- Die Images von Konnektor und Wallet liegen bei Construct-X in einer geschlossenen Registry; dieser Prototyp baut sie
  darum aus den öffentlichen Quellen in festen Ständen.

## Kontakt

Panagiotis Herbe · [panoherbe.com](https://www.panoherbe.com)

---

## Technik für die IT

### Selbst laufen lassen

Voraussetzungen: Docker mit Compose, einige GB freier Arbeitsspeicher (16 Container), Internet für den ersten Bau.

```bash
bau/upstream-bauen.sh          # holt alle Quellen in festen Ständen, baut Konnektor (mit eigener Erweiterung), Wallet,
                               # Katalog, Policy Hub und das Dataspace Protocol TCK
datenraum/start.sh             # startet Testbed, Katalog, Policy Hub, Bestandsdatenbank, PHP-Adapter, Produktpass-Dienst
datenraum/start.sh ablauf      # ganzer Ablauf mit Gaia-X-Prüfung, Ergebnis in nachweis/<Datum>/
datenraum/start.sh tck         # Dataspace Protocol TCK gegen den Konnektor des Herstellers, Ergebnis dsp-tck.json
tests/barrierefreiheit/pruefen.sh http://127.0.0.1:8099 barrierefreiheit.json   # axe, WCAG 2.2 A/AA
datenraum/start.sh stopp       # alles beenden und Daten löschen
```

Die Oberfläche des Herstellers: <http://127.0.0.1:8099/> (Pässe und Prüfungen), `/pass/<id>` (ein Pass), `/ablauf`
(letzter Ablauf), `/api/docs` (Schnittstelle). Nach außen ist nur diese Oberfläche geöffnet, und nur auf 127.0.0.1;
alle Construct-X-Dienste und der PHP-Adapter sprechen nur im Docker-Netz miteinander. `start.sh` prüft das vor jedem
Start an der zusammengeführten Compose-Konfiguration und bricht sonst ab. `start.sh` schreibt die Startzeit
nach `start.json`; ein anderer Ergebnisordner: `NACHWEIS_DIR=…` für Start und Ablauf gleich setzen.

Einzeln prüfen: `docker build --target pruefung adapter-php` (PHP-Lint, PHPUnit), `adapter-php/gegen-datenbank.sh`
(Adapter gegen MariaDB mit den Beispieldaten: Feld für Feld, nur lesend), die JUnit-Tests der Erweiterung laufen in
`bau/upstream-bauen.sh` vor dem Bau des Konnektors.

### Auslieferung prüfen

Jede Version ist ein Tag `v*` mit einem [Release](https://github.com/panoherbe/produktpass-datenraum/releases): Image
des Produktpass-Dienstes als Archiv, seine SBOM (CycloneDX; E-Mail-Adressen der Paketautoren entfernt mit
[`bau/sbom-ohne-mail.py`](bau/sbom-ohne-mail.py), Komponenten, Versionen und Lizenzen bleiben) und der Abschnitt aus
[`CHANGELOG.md`](CHANGELOG.md). Die CI signiert für das Archiv einen Herkunftsnachweis (SLSA Build Provenance) und die
SBOM keyless über Sigstore; GitHub hält beide vor. Prüfen und laden:

```bash
gh release download v0.2.0 -R panoherbe/produktpass-datenraum -p 'produktpass-dienst-image.tar.gz'
gh attestation verify produktpass-dienst-image.tar.gz -R panoherbe/produktpass-datenraum
docker load < produktpass-dienst-image.tar.gz
```

Die CI läuft bei jedem Push: Tests (Python, PHP, Java), Gaia-X-Formen, Geheimnisse im ganzen Verlauf (gitleaks),
Abhängigkeiten und Konfiguration (Trivy), Helm-Chart auf Kubernetes (kind) mit Image-Scan, Barrierefreiheit (axe),
SBOM und Herkunftsnachweis. Die Fremd-Actions der neuen Schritte sind auf Commits festgelegt.

### Feste Stände

| Teil | Stand | Lizenz |
|---|---|---|
| Construct-X-Konnektor `constructx-edc` (Control und Data Plane, PostgreSQL, HashiCorp Vault) | `79dc21c` (26.11.2026) | Apache-2.0 |
| Construct-X-Wallet `wallet`, Startprogramm `con-x-wallet` (EDC Identity Hub, Aussteller) | `05e064d` (26.11.2026) | Apache-2.0 |
| Testbed `script-collection/docker/local-testbed` | `551098b` | Apache-2.0 |
| Construct-X-Kernontologien mit SHACL-Regeln und Referenzdaten | `8bc84b6` | Apache-2.0 / CC BY 4.0 |
| IDTA-Teilmodellvorlagen (in [`vorlagen/idta/`](vorlagen/idta/HERKUNFT.md)) | 02099-1 1.0.2, 02006-3-0 3.0.3, 02023-1-0 1.0.3, 02002-1-0 1.0.4 | CC BY 4.0 |
| Gaia-X-Ontologie mit SHACL-Formen (`@gaia-x/ontology`, beim Bau geholt, Prüfsumme) | 2.5.0 | EPL-2.0 |
| Eclipse Dataspace Components (für die eigene Erweiterung, aus `constructx-edc` übernommen) | 0.18.2 | Apache-2.0 |
| PHP für den Adapter (offizielles Image) | `php:8.4.28-cli-alpine3.24`, PHPUnit 13.5.1 (PHAR, Prüfsumme) | PHP License / BSD-3-Clause |
| Construct-X-Katalog `registry` (Federated Catalogue von Eclipse XFSC), mit Anpassungen für das Testbed ([`bau/katalog-testbed.patch`](bau/katalog-testbed.patch)) | `922a952` (09.12.2026) | Apache-2.0 |
| Graphspeicher des Katalogs: Apache Jena Fuseki (Dockerfile aus dem Katalog-Projekt) | 6.2.0 | Apache-2.0 |
| Construct-X-Policy-Hub `policy-hub` (Backend) | `049e8da` (03.12.2026) | Apache-2.0 |
| Eclipse Dataspace TCK `dsp-tck` (Dataspace Protocol 2025-1) | v1.0.3 (`817f62f`) | Apache-2.0 |
| axe-core und Playwright (Barrierefreiheit, im offiziellen Playwright-Image) | 4.14.1 / 1.65.2 | MPL-2.0 / Apache-2.0 |
| SBOM: syft über `anchore/sbom-action`; Herkunftsnachweis: `actions/attest-build-provenance`, `actions/attest-sbom` | v0.24.4 / v4.2.2 / v4.1.0 (Commit-fest) | Apache-2.0 / MIT / MIT |
| Python-Abhängigkeiten | [`requirements.txt`](requirements.txt) (fest aufgelöst) | je Paket |

Hinweis beim Bauen: `wallet` auf `develop` kompilierte am 07.12.2026 nach dem Wechsel auf EDC 1.0-SNAPSHOT nicht
(`featureKey()` unbekannt); darum der Stand `05e064d` (EDC 0.18.2, passend zum Konnektor). Die Superuser-Erweiterung der
Wallet ist ein Git-Submodul; das Bau-Skript holt es mit.

### Aufbau

| Ordner | Inhalt |
|---|---|
| [`adapter-php/`](adapter-php/) | REST-Adapter der Bestandsplattform (PHP 8.4, PDO MySQL, nur lesend), PHPUnit-Tests, Probe gegen MariaDB |
| [`edc-erweiterung/`](edc-erweiterung/) | eigene EDC-Erweiterung (Java): Konnektor nimmt nur Datenangebote mit `pruefstatus = freigegeben` an, mit JUnit-Test; [`bau/erweiterung-einhaengen.sh`](bau/erweiterung-einhaengen.sh) baut sie in die Control Plane ein |
| [`wandler/`](wandler/) | Stammdaten lesen (direkt oder über den Adapter, mit Feldvergleich), IDTA-Vorlagen füllen (Kennungen immer aus der Vorlage), RDF nach Construct-X, Prüfungen, Gaia-X |
| [`formen/produktpass.ttl`](formen/produktpass.ttl) | eigene SHACL-Regeln für Bauprodukte (Brandverhalten, Zusatzklassen, Bewertungssystem) |
| [`dienst/`](dienst/) | Produktpass-Dienst (FastAPI): AAS-Abruf für die Data Plane, RDF, Gaia-X, Oberfläche |
| [`datenraum/`](datenraum/) | Compose-Ergänzung zum Construct-X-Testbed (mit Katalog und Policy Hub), Ablauf als Skript mit Prüfungen und Gegenproben, [`tck.py`](datenraum/tck.py) für das Dataspace Protocol TCK |
| [`bau/`](bau/) | Bau aller Construct-X-Teile aus den Quellen in festen Ständen ([`upstream.env`](bau/upstream.env)), Anpassungen am Katalog für das Testbed |
| [`deploy/helm/`](deploy/helm/produktpass-dienst/) | Helm-Chart (nicht-root, nur lesbares Dateisystem, NetworkPolicy), [`deploy/kind-probe.sh`](deploy/kind-probe.sh) |
| [`tests/`](tests/) | Wandler, Vorlagen-Semantik, eingespielte Fehler je Regel, Gaia-X-Konformität, Feldvergleich der Quellen, PHP-Adapter gegen die Datenbank, Vergleich der Richtlinien, [Barrierefreiheit](tests/barrierefreiheit/) (axe) |
| [`CHANGELOG.md`](CHANGELOG.md) | Versionen: was drin ist, was nicht |
| [`nachweis/`](nachweis/) | Ergebnisdateien der Messläufe |

### Lizenz

Apache-2.0 (siehe [`LICENSE`](LICENSE)). Die IDTA-Vorlagen in `vorlagen/idta/` stehen unter CC BY 4.0 (Herkunft dort).
