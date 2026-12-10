# Produktpass im Datenraum

**Ein Hersteller macht aus den Stammdaten seiner bestehenden Plattform digitale Produktpässe für Bauprodukte, prüft sie
automatisch und teilt sie über einen Datenraum nur mit den Betrieben, die sie sehen dürfen. Das läuft heute, auf den
offenen Komponenten von [Construct-X](https://github.com/project-construct-x).**

**[▶ Rundgang ansehen (66 s)](https://www.panoherbe.com/projekte#produktpass-datenraum)** · gemessen am 10.12.2026 mit erfundenen Beispieldaten:
**4 von 4** freigegebenen Pässen per Vertrag unverändert angekommen · **18 von 18** Prüfungen bestanden ·
**0 Meldungen** bei der Gaia-X-Prüfung

![Rundgang in fünf Szenen: Übersicht des Herstellers mit vier geprüften und einem gesperrten Pass, ein Pass mit Brandverhalten, CO₂-Fußabdruck und Leistungserklärung, vier Prüfungen und vier Teilmodelle nach IDTA, der gesperrte Pass mit den SHACL-Meldungen, der Ablauf im Datenraum mit allen Prüfungen und den angekommenen Pässen](medien/rundgang.gif)

Rundgang, 66 s, ohne Ton, aufgenommen am 10.12.2026 auf dem Messlauf dieses Tages: [MP4 herunterladen](medien/rundgang.mp4) (2,6 MB).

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

Gemessen am 10.12.2026 auf dem Code-Stand `d594f74` (Version 0.3.0), Ergebnisdateien in
[`nachweis/2026-12-10/`](nachweis/2026-12-10/). Alle Hersteller- und Produktdaten sind **erfundene Beispieldaten**.
Zeiten sind obere Grenzen: Der Messrechner war zeitweise von anderen Aufgaben belastet.

| Was Sie brauchen | Läuft hier schon | Gemessen |
|---|---|---|
| Anbindung an Ihre Bestandsplattform (PHP/Java/MySQL) | **REST-Adapter in PHP 8.4** (PDO MySQL, nur lesender Datenbankbenutzer): `GET /api/artikel` und `GET /api/artikel/{artikelnummer}`. Der Produktpass-Dienst liest darüber; wahlweise direkt aus der Datenbank | über den Adapter Feld für Feld dieselben Stammdaten wie direkt aus der Datenbank: 144 von 144 Feldern (5 Artikel, 1 Hersteller) |
| Produktpass aus den vorhandenen Daten, ohne Abtippen | Liest die Stammdaten der Bestandsplattform (MySQL/MariaDB) und baut je Produkt eine **Verwaltungsschale (AAS)** mit vier Teilmodellen: DPP-Metadaten nach **IDTA 02099-1** (stützt sich auf EN 18223), Typenschild **IDTA 02006-3-0**, CO₂-Fußabdruck **IDTA 02023-1-0** (EN 15804, A1–A3) und Leistungserklärung | 5 Artikel gelesen, 4 Teilmodelle je Pass |
| Produktdaten aus dem Katalog für den Großhandel | Liest einen **BMEcat-Katalog mit ETIM-Merkmalen** (Klasse, Aderzahl, Querschnitt, Nennspannung, Brandverhalten nach EN 13501-6 …) und baut daraus dieselben Verwaltungsschalen und dasselbe RDF; jedes Merkmal wird abgebildet oder gemeldet | 5 von 5 Artikeln gewandelt, 99 von 99 Merkmalen abgebildet; Feld für Feld gleich wie aus der Datenbank (144 Felder), 4 von 4 freigegebenen Verwaltungsschalen gleich wie im Dienst, 1 gesperrt (Beispielkatalog mit denselben erfundenen Artikeln) |
| Nur geprüfte Daten verlassen das Haus | Prüft jeden Pass gegen das AAS-Metamodell, die Pflichtangaben der IDTA-Vorlagen, die **SHACL-Regeln der Construct-X-Kernontologien** und fachliche Regeln für Kabel (EN 13501-6, EN 50575). Dazu sperrt der Konnektor selbst: eine **eigene EDC-Erweiterung (Java)** nimmt nur Datenangebote mit Prüfstatus „freigegeben“ an, auch wenn jemand am Dienst vorbei anbietet | 4 freigegeben, 1 gesperrt (Fehler mit Absicht eingespielt); der gesperrte Pass, am Dienst vorbei angeboten: vom Konnektor abgewiesen (HTTP 400) |
| Datenraum mit souveränen Konnektoren | **Construct-X-Konnektor (Eclipse Dataspace Components) und Construct-X-Wallet, aus den öffentlichen Quellen gebaut**; did:web, Mitgliedsnachweis als Verifiable Credential, Vertrag über das Dataspace Protocol, Abruf über die Data Plane | 4 von 4 Pässen unverändert angekommen (SHA-256), ganzer Ablauf mit 75 Schritten in unter 45 s |
| Nutzungsbedingungen, die wirklich gelten | Rollen im Mitgliedsnachweis (VC 2.0), ausgewertet von der ABAC-Erweiterung des Construct-X-Konnektors: Katalog und Vertrag nur für berechtigte Rollen | Prüfbericht für den Elektrobetrieb unsichtbar; Vertrag nur für Fachbetriebe: ein Mitglied ohne diese Rolle und eine Anfrage auf das verborgene Angebot enden ohne Vertrag |
| Richtlinien an einer Stelle pflegen | **Construct-X Policy Hub**: Zugang und Vertrag als Richtlinien mit Klartext angelegt, als ODRL abgerufen und so in den Konnektor übernommen; der Ablauf vergleicht danach Policy Hub und Konnektor | 4 von 4 Richtlinien mit denselben Bedingungen im Konnektor; die zwei Zugangsrichtlinien mit Aktion `odrl:use` statt der Catena-X-Aktion `access`, die der Konnektor ablehnt (HTTP 400); die Gegenproben enden ohne Vertrag |
| Angebote im Katalog finden | **Construct-X-Katalog** (registry) im Testbed: der Hersteller registriert sein Dienstangebot (Gaia-X), der Elektrobetrieb sucht per SPARQL; beide melden sich über DCP mit dem Mitgliedsnachweis aus der eigenen Wallet an | Registrieren mit Nachweis: HTTP 201; Suche des Elektrobetriebs: 1 Treffer (das Angebot); ohne Nachweis weder Registrieren noch Suche (HTTP 401). Dafür zehn Anpassungen am Katalog für das Testbed (siehe unten) |
| Zusammenspiel nach dem Dataspace Protocol | **Eclipse Dataspace TCK** v1.0.3 gegen den Konnektor des Herstellers, mit der Vorbereitung, die das TCK verlangt (Testdaten, Vereinbarungen, Auslöse-Endpunkt; [`edc-tck/`](edc-tck/HERKUNFT.md)) und mit eingeschalteter Anmeldung über DCP | **48 von 65** Tests bestanden (0.2.0: 9): Metadaten 1 von 1, Katalog 2 von 3, Vertragsverhandlung als Anbieter 6 von 15, als Verbraucher 11 von 16, Übertragung als Anbieter 14 von 15, als Verbraucher 14 von 15. Die 17 übrigen je Test mit Grund (siehe unten) |
| Gaia-X-konforme Beschreibung des Angebots | Selbstbeschreibung (Teilnehmer, Dienstangebot, Ressource), geprüft gegen die **offiziellen Gaia-X-Formen** (Ontologie 2.5.0) | 0 Meldungen |
| Betrieb, Tests und Auslieferung | Docker Compose für den ganzen Datenraum, **Helm-Chart** für den Dienst, **Ausrollen mit Argo CD** (Application aus dem Helm-Chart), CI mit Tests (Python, PHP, Java), Geheimnis- und Schwachstellen-Scan, Probelauf auf Kubernetes; **SBOM und Herkunftsnachweis** (keyless signiert), Releases mit [CHANGELOG](CHANGELOG.md) | 16 Container in unter 35 s gestartet; Argo CD v3.6.6: Application „Synced/Healthy“ nach 4 s, 4 freigegebene Pässe; 28 Python-, 3 Integrations-, 4 PHPUnit- und 4 JUnit-Tests grün; CI für diesen Stand: in GitHub Actions nach der Veröffentlichung (0.2.0: alle Jobs grün, Release mit SBOM und signiertem Herkunftsnachweis) |
| Bedienbar für alle | Oberfläche ohne Skripte und Fremdschriften; **axe** prüft jede Seite gegen WCAG 2.2 A/AA, in der CI bei jedem Push | 0 Verstöße auf 7 Seiten (Übersicht, Ablauf, alle 5 Pässe); einen Farbkontrast auf der Übersicht meldet axe zum Prüfen von Hand |
| Austauschbare Bausteine | Versuch: Wallet des Elektrobetriebs gegen den `ssi-dim-wallet-stub` (Construct-X-Fork) tauschen, jeder Schritt mit Antwort | **nicht tauschbar**: 3 von 5 Schritten gelingen (DID-Dokument, Zugangstoken, SI-Token), der Mitgliedsnachweis kommt nicht beim Hersteller an; Gründe siehe unten |

## In zwei Minuten selbst prüfen

**Kurz:** Ergebnisdateien lesen oder den ganzen Datenraum mit wenigen Befehlen selbst starten.

- **Ergebnis lesen (eine Minute):** [`nachweis/2026-12-10/ablauf.json`](nachweis/2026-12-10/ablauf.json) zeigt jeden der
  75 Schritte mit Dauer und die 18 Prüfungen, darunter fünf Gegenproben (gesperrter Pass, Mitglied ohne
  Fachbetriebs-Rolle, verborgenes Angebot, Katalog ohne Mitgliedsnachweis beim Registrieren und bei der Suche) mit dem
  Grund, den Konnektor oder Katalog nennen; dazu die Richtlinien aus dem Policy Hub im Vergleich mit dem Konnektor. Ein
  abgerufener Pass liegt in [`abgerufen/`](nachweis/2026-12-10/abgerufen/), alle Pässe mit ihren Prüfergebnissen in
  [`paesse.json`](nachweis/2026-12-10/paesse.json), die Tests in [`tests.txt`](nachweis/2026-12-10/tests.txt).
- **Katalog:** [`katalog.json`](nachweis/2026-12-10/katalog.json) (Registrieren, Suche mit Abfrage und Treffer) und
  [`katalog-log.txt`](nachweis/2026-12-10/katalog-log.txt) (was der Katalog bei der Anmeldung über DCP geprüft hat: SI-Token,
  Nachweis aus der Wallet, Signaturen von Inhaber und Aussteller).
- **BMEcat mit ETIM:** [`bmecat.json`](nachweis/2026-12-10/bmecat.json) (Artikel, Merkmale, Feldvergleich mit der Datenbank) zum
  Beispielkatalog [`daten/bmecat/kabel-beispiel.xml`](daten/bmecat/kabel-beispiel.xml).
- **Dataspace Protocol TCK:** [`dsp-tck.json`](nachweis/2026-12-10/dsp-tck.json) je Test und Testgruppe mit dem Grund
  jedes Fehlschlags, die Ausgabe des TCK in [`dsp-tck.log`](nachweis/2026-12-10/dsp-tck.log).
- **Wallet-Tausch:** [`wallet-tausch.json`](nachweis/2026-12-10/wallet-tausch.json) (jeder Schritt mit Antwort des Stubs).
- **Argo CD:** [`argocd.json`](nachweis/2026-12-10/argocd.json) (Zustand der Application, Ressourcen, Pässe).
- **Barrierefreiheit:** [`barrierefreiheit.json`](nachweis/2026-12-10/barrierefreiheit.json) (axe, jede Seite).
- **Gaia-X prüfen:** [`gaia-x-selbstbeschreibung.jsonld`](nachweis/2026-12-10/gaia-x-selbstbeschreibung.jsonld) und das
  Prüfergebnis [`gaia-x-pruefung.json`](nachweis/2026-12-10/gaia-x-pruefung.json).
- **Lieferkette:** SBOM, Image-Archiv und signierter Herkunftsnachweis am
  [Release v0.2.0](https://github.com/panoherbe/produktpass-datenraum/releases/tag/v0.2.0) (für 0.3.0 nach der
  Veröffentlichung), Prüfbefehl unter [Auslieferung prüfen](#auslieferung-prüfen).
- **Selbst laufen lassen:** siehe [Technik](#technik-für-die-it). Beim ersten Mal dauert der Bau aller Teile aus den
  Quellen einige Minuten, danach unter 35 s Start, unter 45 s Ablauf und etwa 6 min TCK.

## Wie der Ablauf aussieht

**Kurz:** Nur geprüfte Pässe gehen in den Datenraum, und nur berechtigte Betriebe bekommen einen Vertrag.

```mermaid
flowchart LR
  subgraph Hersteller
    DB[(Bestandsdatenbank<br/>MySQL/MariaDB)] -->|nur lesend| A[REST-Adapter<br/>PHP 8.4]
    A --> W[Produktpass-Dienst<br/>AAS + RDF + Prüfung]
    BM[BMEcat-Katalog<br/>ETIM-Merkmale] -->|gleiche Stammdaten| W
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
  WH -.->|Dienstangebot registrieren, DCP| K[(Construct-X-Katalog<br/>Anmeldung über DCP)]
  WB -.->|suchen, DCP| K
```

1. Der **Aussteller** gibt Hersteller und Elektrobetrieb je einen Mitgliedsnachweis mit ihrer Rolle.
2. Der **Hersteller** liest seine Stammdaten über den PHP-Adapter seiner Plattform (oder aus seinem BMEcat-Katalog
   mit ETIM-Merkmalen, dann mit genau denselben Pässen), wandelt sie in Produktpässe, prüft
   sie und bietet nur die geprüften im Datenraum an, mit Regeln aus dem **Policy Hub**: sehen dürfen alle Mitglieder,
   einen Vertrag bekommen Fachbetriebe und Planer, den Prüfbericht nur Prüfstellen. Sein Konnektor nimmt ein Angebot
   ohne Freigabe gar nicht erst an. Sein Dienstangebot (Gaia-X-Selbstbeschreibung) registriert er beim
   **Construct-X-Katalog**; der Katalog holt dafür seinen Mitgliedsnachweis über DCP aus seiner Wallet und prüft ihn.
3. Der **Elektrobetrieb** findet das Angebot per Suche im Construct-X-Katalog (ebenfalls nur mit Mitgliedsnachweis),
   fragt den Angebotskatalog des Hersteller-Konnektors ab (DSP), schließt je Pass einen Vertrag und holt ihn über die
   Data Plane.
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
- **Katalog nur mit Anpassungen:** Damit Construct-X-Katalog (registry, Stand 09.12.2026) und Construct-X-Wallet über
  DCP zusammenarbeiten, sind im Testbed zehn Abweichungen überbrückt ([`bau/katalog-testbed.patch`](bau/katalog-testbed.patch),
  jede hinter einem Schalter), darunter: Der Katalog erkennt ein VC-2.0-JWT nur am Kopf `typ`, den die Wallet nicht
  setzt (der Standard empfiehlt ihn, verlangt ihn nicht). Ein Mitgliedsnachweis als VC 1.1 bleibt für den Katalog
  unlesbar. Die Selbstbeschreibung im Katalog ist Klartext-RDF, nicht signiert.
- **Policy Hub:** Zugangsrichtlinien tragen dort die Catena-X-Aktion `access`, die der Construct-X-Konnektor ablehnt;
  der Ablauf setzt dann nur die Aktion auf `odrl:use`, die Bedingungen übernimmt er unverändert.
- **Wallet nicht tauschbar gegen `ssi-dim-wallet-stub`.** Als Wallet des Elektrobetriebs liefert der Stub DID-Dokument,
  Zugangstoken und SI-Token, aber keinen Mitgliedsnachweis an den Hersteller (3 von 5 Schritten,
  [`wallet-tausch.json`](nachweis/2026-12-10/wallet-tausch.json)): Er nimmt laut Quelltext nur Tokens seiner
  eigenen Identitäten an (Anfrage aus der Construct-X-Wallet: HTTP 500), erwartet Kurznamen als Nachweistyp (eine IRI
  trennt er am Doppelpunkt: HTTP 400), stellt nur eigene Catena-X-Nachweise aus (laut Quelltext vier Typen; gemessen: Mitgliedsnachweis mit
  `holderIdentifier` und `memberOf`, ohne Rolle, ausgestellt vom Stub selbst statt vom Construct-X-Aussteller) und hat
  keine Schnittstelle, über die ein fremder Aussteller einen Nachweis ablegen könnte (HTTP 404). Der Stub ist für
  Catena-X-Tests gebaut (Identitäten sind BPN); für Construct-X bräuchte er diese vier Änderungen. Der Konnektor des
  Betriebs wurde darum nicht auf den Stub umgestellt.
- **Dataspace Protocol TCK: 17 von 65 Tests bestehen nicht** (48 bestehen, mit der Vorbereitung aus
  [`edc-tck/`](edc-tck/HERKUNFT.md); ohne sie waren es 9). Die übrigen scheitern an vier Stellen, gemessen in
  [`dsp-tck.json`](nachweis/2026-12-10/dsp-tck.json) und im Log des Konnektors:
  (1) Die Katalogantwort weicht vom DSP-Schema ab (einzelne Werte statt Listen; 1 Test).
  (2) Als Anbieter schickt der Konnektor kein eigenes Angebot (9 Tests): EDC 0.18.2 bildet für diese Nachricht keinen
  Scope, und ohne Scope stellt die Wallet über DCP kein Token aus („Scope string invalid“). Das ist Verhalten des
  Konnektors selbst; im regulären Ablauf schickt der Anbieter nie ein Gegenangebot.
  (3) Als Verbraucher lehnt der Konnektor die Vereinbarung des TCK ab (5 Tests, „Invalid provider credentials“): Das TCK
  nennt sich in der Vereinbarung fest `TCK_PARTICIPANT`, der Konnektor kennt es über DCP aber unter der DID, mit deren
  Token es anfragt. EDC selbst testet ohne Anmeldung (eigener Identitätsdienst ohne Prüfung); hier bleibt die Anmeldung
  an, darum bleibt diese Lücke.
  (4) Pausieren und Fortsetzen einer laufenden Übertragung mit echter Data Plane (je 1 Test als Anbieter und als
  Verbraucher) erreicht den erwarteten Zustand nicht; die Ursache ist nicht weiter untersucht.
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
bau/upstream-bauen.sh          # holt alle Quellen in festen Ständen, baut Konnektor (mit den eigenen Erweiterungen),
                               # Wallet, Katalog, Policy Hub, das Dataspace Protocol TCK und den ssi-dim-wallet-stub
datenraum/start.sh             # startet Testbed, Katalog, Policy Hub, Bestandsdatenbank, PHP-Adapter, Produktpass-Dienst
datenraum/start.sh ablauf      # ganzer Ablauf mit BMEcat- und Gaia-X-Prüfung, Ergebnis in nachweis/<Datum>/
datenraum/start.sh tck         # Dataspace Protocol TCK gegen den Konnektor des Herstellers, Ergebnis dsp-tck.json
datenraum/start.sh wallettausch  # ssi-dim-wallet-stub als Wallet des Elektrobetriebs, Ergebnis wallet-tausch.json
tests/barrierefreiheit/pruefen.sh http://127.0.0.1:8099 barrierefreiheit.json   # axe, WCAG 2.2 A/AA
datenraum/start.sh stopp       # alles beenden und Daten löschen
deploy/argocd-probe.sh         # Argo CD auf kind: Dienst aus dem Helm-Chart ausrollen, bis Synced/Healthy
python -m wandler.bmecat daten/bmecat/kabel-beispiel.xml --ausgabe aus/   # BMEcat-Katalog wandeln (ohne Datenraum)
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
gh release download v0.3.0 -R panoherbe/produktpass-datenraum -p 'produktpass-dienst-image.tar.gz'
gh attestation verify produktpass-dienst-image.tar.gz -R panoherbe/produktpass-datenraum
docker load < produktpass-dienst-image.tar.gz
```

Die CI läuft bei jedem Push: Tests (Python, PHP, Java), Gaia-X-Formen, Geheimnisse im ganzen Verlauf (gitleaks),
Abhängigkeiten und Konfiguration (Trivy), Helm-Chart auf Kubernetes (kind) mit Image-Scan, Ausrollen mit Argo CD
(Application aus dem Helm-Chart, bis „Synced/Healthy“), Barrierefreiheit (axe), SBOM und Herkunftsnachweis. Die
Fremd-Actions der neuen Schritte sind auf Commits festgelegt.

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
| Vorbereitung des Konnektors für das TCK ([`edc-tck/`](edc-tck/HERKUNFT.md)), übernommen aus Eclipse EDC `system-tests/tck/tck-extension` und angepasst | v0.18.2 | Apache-2.0 |
| `ssi-dim-wallet-stub` (Construct-X-Fork von eclipse-tractusx), Laufzeit ohne Datenbank, für den Wallet-Tausch | `ec77273` (17.02.2026) | Apache-2.0 |
| Argo CD (Kern-Installation `core-install.yaml`, Prüfsumme in [`deploy/argocd-probe.sh`](deploy/argocd-probe.sh)) | v3.6.6 | Apache-2.0 |
| BMEcat: nur der Aufbau (Elementnamen) nach BMEcat 2005 des BME e. V.; die Spezifikation liegt nicht bei, der Beispielkatalog ist nicht gegen ihr XSD geprüft | 2005 | – |
| ETIM: nur Klassen- und Merkmalskennungen als Verweis (EC003248, EC003249; EF000060, EF000167, EF001615, EF001622, EF001790, EF001792, EF003921, EF011577 bis EF011580, EF016498), nachgesehen am 10.12.2026 im öffentlichen [ETIM-Viewer](https://viewer.etim-international.com/class/EC003248); keine Auszüge aus dem ETIM-Modell oder aus Datenbanken; Wertkennungen (EV…) waren dort nicht frei nachprüfbar, darum stehen Werte als Klartext (Platzhalter) | ETIM 11.0 | – |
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
| [`edc-tck/`](edc-tck/HERKUNFT.md) | Vorbereitung des Konnektors für das Dataspace Protocol TCK (Testdaten, Wächter, Auslöse-Endpunkt), aus Eclipse EDC übernommen; nur während `datenraum/start.sh tck` eingeschaltet |
| [`daten/bmecat/`](daten/bmecat/kabel-beispiel.xml) | Beispielkatalog im Aufbau von BMEcat mit ETIM-Merkmalen (erfundene Beispieldaten, dieselben Artikel wie die Bestandsdatenbank) |
| [`wandler/`](wandler/) | Stammdaten lesen (direkt, über den Adapter oder aus einem BMEcat-Katalog mit ETIM-Merkmalen, [`bmecat.py`](wandler/bmecat.py)), IDTA-Vorlagen füllen (Kennungen immer aus der Vorlage), RDF nach Construct-X, Prüfungen, Gaia-X |
| [`formen/produktpass.ttl`](formen/produktpass.ttl) | eigene SHACL-Regeln für Bauprodukte (Brandverhalten, Zusatzklassen, Bewertungssystem) |
| [`dienst/`](dienst/) | Produktpass-Dienst (FastAPI): AAS-Abruf für die Data Plane, RDF, Gaia-X, Oberfläche |
| [`datenraum/`](datenraum/) | Compose-Ergänzung zum Construct-X-Testbed (mit Katalog, Policy Hub und Wallet-Stub), Ablauf als Skript mit Prüfungen und Gegenproben, [`tck.py`](datenraum/tck.py) für das Dataspace Protocol TCK, [`wallettausch.py`](datenraum/wallettausch.py) für den Wallet-Tausch |
| [`bau/`](bau/) | Bau aller Construct-X-Teile aus den Quellen in festen Ständen ([`upstream.env`](bau/upstream.env)), Anpassungen am Katalog für das Testbed |
| [`deploy/helm/`](deploy/helm/produktpass-dienst/) | Helm-Chart (nicht-root, nur lesbares Dateisystem, NetworkPolicy), [`deploy/kind-probe.sh`](deploy/kind-probe.sh); Ausrollen mit Argo CD: [`deploy/argocd/`](deploy/argocd/application.yaml) und [`deploy/argocd-probe.sh`](deploy/argocd-probe.sh) |
| [`tests/`](tests/) | Wandler, Vorlagen-Semantik, eingespielte Fehler je Regel, Gaia-X-Konformität, Feldvergleich der Quellen, BMEcat/ETIM, PHP-Adapter gegen die Datenbank, Vergleich der Richtlinien, [Barrierefreiheit](tests/barrierefreiheit/) (axe) |
| [`CHANGELOG.md`](CHANGELOG.md) | Versionen: was drin ist, was nicht |
| [`nachweis/`](nachweis/) | Ergebnisdateien der Messläufe |

### Lizenz

Apache-2.0 (siehe [`LICENSE`](LICENSE)). Die IDTA-Vorlagen in `vorlagen/idta/` stehen unter CC BY 4.0 (Herkunft dort).
