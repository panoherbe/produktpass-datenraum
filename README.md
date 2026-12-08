# Produktpass im Datenraum

**Ein Hersteller macht aus den Stammdaten seiner bestehenden Plattform digitale Produktpässe für Bauprodukte, prüft sie
automatisch und teilt sie über einen Datenraum nur mit den Betrieben, die sie sehen dürfen. Das läuft heute, auf den
offenen Komponenten von [Construct-X](https://github.com/project-construct-x).**

**[▶ Rundgang ansehen (66 s)](https://www.panoherbe.com/projekte#produktpass-datenraum)** · gemessen am 08.12.2026 mit erfundenen Beispieldaten:
**4 von 4** freigegebenen Pässen per Vertrag unverändert angekommen · **13 von 13** Prüfungen bestanden ·
**0 Meldungen** bei der Gaia-X-Prüfung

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

**Kurz:** Jede Anforderung hat hier einen laufenden Teil und eine gemessene Zahl.

Gemessen am 08.12.2026 (zweiter Messlauf des Tages), Ergebnisdateien in [`nachweis/2026-12-08-2/`](nachweis/2026-12-08-2/). Alle
Hersteller- und Produktdaten sind **erfundene Beispieldaten**.

| Was Sie brauchen | Läuft hier schon | Gemessen |
|---|---|---|
| Anbindung an Ihre Bestandsplattform (PHP/Java/MySQL) | **REST-Adapter in PHP 8.4** (PDO MySQL, nur lesender Datenbankbenutzer): `GET /api/artikel` und `GET /api/artikel/{artikelnummer}`. Der Produktpass-Dienst liest darüber; wahlweise direkt aus der Datenbank | über den Adapter Feld für Feld dieselben Stammdaten wie direkt aus der Datenbank: 144 von 144 Feldern (5 Artikel, 1 Hersteller) |
| Produktpass aus den vorhandenen Daten, ohne Abtippen | Liest die Stammdaten der Bestandsplattform (MySQL/MariaDB) und baut je Produkt eine **Verwaltungsschale (AAS)** mit vier Teilmodellen: DPP-Metadaten nach **IDTA 02099-1** (stützt sich auf EN 18223), Typenschild **IDTA 02006-3-0**, CO₂-Fußabdruck **IDTA 02023-1-0** (EN 15804, A1–A3) und Leistungserklärung | 5 Artikel gelesen, 4 Teilmodelle je Pass |
| Nur geprüfte Daten verlassen das Haus | Prüft jeden Pass gegen das AAS-Metamodell, die Pflichtangaben der IDTA-Vorlagen, die **SHACL-Regeln der Construct-X-Kernontologien** und fachliche Regeln für Kabel (EN 13501-6, EN 50575). Dazu sperrt der Konnektor selbst: eine **eigene EDC-Erweiterung (Java)** nimmt nur Datenangebote mit Prüfstatus „freigegeben“ an, auch wenn jemand am Dienst vorbei anbietet | 4 freigegeben, 1 gesperrt (Fehler mit Absicht eingespielt); der gesperrte Pass, am Dienst vorbei angeboten: vom Konnektor abgewiesen (HTTP 400) |
| Datenraum mit souveränen Konnektoren | **Construct-X-Konnektor (Eclipse Dataspace Components) und Construct-X-Wallet, aus den öffentlichen Quellen gebaut**; did:web, Mitgliedsnachweis als Verifiable Credential, Vertrag über das Dataspace Protocol, Abruf über die Data Plane | 4 von 4 Pässen unverändert angekommen (SHA-256), ganzer Ablauf 35,4 s |
| Nutzungsbedingungen, die wirklich gelten | Rollen im Mitgliedsnachweis, ausgewertet von der ABAC-Erweiterung des Construct-X-Konnektors: Katalog und Vertrag nur für berechtigte Rollen | Prüfbericht für den Elektrobetrieb unsichtbar; Vertrag nur für Fachbetriebe: ein Mitglied ohne diese Rolle und eine Anfrage auf das verborgene Angebot enden ohne Vertrag |
| Gaia-X-konforme Beschreibung des Angebots | Selbstbeschreibung (Teilnehmer, Dienstangebot, Ressource), geprüft gegen die **offiziellen Gaia-X-Formen** (Ontologie 2.5.0) | 0 Meldungen |
| Betrieb, Tests und Auslieferung | Docker Compose für den ganzen Datenraum, **Helm-Chart** für den Dienst, CI mit Tests (Python, PHP, Java), Geheimnis- und Schwachstellen-Scan und einem Probelauf auf Kubernetes | alle 12 Dienste in unter 20 s gestartet; 17 Python-, 3 Integrations-, 4 PHPUnit- und 4 JUnit-Tests grün |

## In zwei Minuten selbst prüfen

**Kurz:** Ergebnisdateien lesen oder den ganzen Datenraum mit drei Befehlen selbst starten.

- **Ergebnis lesen (eine Minute):** [`nachweis/2026-12-08-2/ablauf.json`](nachweis/2026-12-08-2/ablauf.json) zeigt jeden der
  58 Schritte mit Dauer und die 13 Prüfungen, darunter drei Gegenproben (gesperrter Pass, Mitglied ohne
  Fachbetriebs-Rolle, verborgenes Angebot) mit dem Grund, den der Konnektor nennt; ein abgerufener Pass liegt in
  [`nachweis/2026-12-08-2/abgerufen/`](nachweis/2026-12-08-2/abgerufen/), alle Pässe mit ihren Prüfergebnissen in
  [`paesse.json`](nachweis/2026-12-08-2/paesse.json), die Tests in [`tests.txt`](nachweis/2026-12-08-2/tests.txt).
- **Gaia-X prüfen:** [`gaia-x-selbstbeschreibung.jsonld`](nachweis/2026-12-08-2/gaia-x-selbstbeschreibung.jsonld) und das
  Prüfergebnis [`gaia-x-pruefung.json`](nachweis/2026-12-08-2/gaia-x-pruefung.json).
- **Selbst laufen lassen:** siehe [Technik](#technik-für-die-it). Drei Befehle; beim ersten Mal dauert der Bau
  von Konnektor und Wallet einige Minuten, danach unter 20 s Start und etwa 35 s Ablauf.

## Wie der Ablauf aussieht

**Kurz:** Nur geprüfte Pässe gehen in den Datenraum, und nur berechtigte Betriebe bekommen einen Vertrag.

```mermaid
flowchart LR
  subgraph Hersteller
    DB[(Bestandsdatenbank<br/>MySQL/MariaDB)] -->|nur lesend| A[REST-Adapter<br/>PHP 8.4]
    A --> W[Produktpass-Dienst<br/>AAS + RDF + Prüfung]
    W -->|nur geprüfte Pässe| CP[Construct-X-Konnektor<br/>mit Erweiterung: nur freigegebene Angebote]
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
2. Der **Hersteller** liest seine Stammdaten über den PHP-Adapter seiner Plattform, wandelt sie in Produktpässe, prüft
   sie und bietet nur die geprüften im Datenraum an, mit Regeln: sehen dürfen alle Mitglieder, einen Vertrag bekommen
   Fachbetriebe und Planer, den Prüfbericht nur Prüfstellen. Sein Konnektor nimmt ein Angebot ohne Freigabe gar nicht erst an.
3. Der **Elektrobetrieb** fragt den Katalog ab, schließt je Pass einen Vertrag und holt ihn über die Data Plane.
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
- **Noch nicht eingebunden:** Policy Hub und Federated Catalogue von Construct-X sowie weitere Wallet-Lösungen.
  Die Bestandsplattform ist hier ihre Datenbank mit einem kleinen PHP-Adapter; Quellcode und Datenmodell der echten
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

Voraussetzungen: Docker mit Compose, einige GB freier Arbeitsspeicher (zwölf Container), Internet für den ersten Bau.

```bash
bau/upstream-bauen.sh          # holt Construct-X-Quellen in festen Ständen, baut Konnektor (mit eigener Erweiterung) und Wallet
datenraum/start.sh             # startet Testbed, Bestandsdatenbank, PHP-Adapter, Produktpass-Dienst (unter 20 s)
datenraum/start.sh ablauf      # ganzer Ablauf mit Gaia-X-Prüfung, Ergebnis in nachweis/<Datum>/ (ca. 35 s)
datenraum/start.sh stopp       # alles beenden und Daten löschen
```

Die Oberfläche des Herstellers: <http://127.0.0.1:8099/> (Pässe und Prüfungen), `/pass/<id>` (ein Pass), `/ablauf`
(letzter Ablauf), `/api/docs` (Schnittstelle). Nach außen ist nur diese Oberfläche geöffnet, und nur auf 127.0.0.1;
alle Construct-X-Dienste und der PHP-Adapter sprechen nur im Docker-Netz miteinander. `start.sh` schreibt die Startzeit
nach `start.json`; ein anderer Ergebnisordner: `NACHWEIS_DIR=…` für Start und Ablauf gleich setzen.

Einzeln prüfen: `docker build --target pruefung adapter-php` (PHP-Lint, PHPUnit), `adapter-php/gegen-datenbank.sh`
(Adapter gegen MariaDB mit den Beispieldaten: Feld für Feld, nur lesend), die JUnit-Tests der Erweiterung laufen in
`bau/upstream-bauen.sh` vor dem Bau des Konnektors.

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
| [`datenraum/`](datenraum/) | Compose-Ergänzung zum Construct-X-Testbed, Ablauf als Skript mit Prüfungen und Gegenproben |
| [`deploy/helm/`](deploy/helm/produktpass-dienst/) | Helm-Chart (nicht-root, nur lesbares Dateisystem, NetworkPolicy), [`deploy/kind-probe.sh`](deploy/kind-probe.sh) |
| [`tests/`](tests/) | Wandler, Vorlagen-Semantik, eingespielte Fehler je Regel, Gaia-X-Konformität, Feldvergleich der Quellen, PHP-Adapter gegen die Datenbank |
| [`nachweis/`](nachweis/) | Ergebnisdateien der Messläufe |

### Lizenz

Apache-2.0 (siehe [`LICENSE`](LICENSE)). Die IDTA-Vorlagen in `vorlagen/idta/` stehen unter CC BY 4.0 (Herkunft dort).
