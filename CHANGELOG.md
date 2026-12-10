# Änderungen

Alle Versionen dieses Prototyps mit dem, was drin ist, und dem, was (noch) nicht drin ist. Jede Version hat einen
Messlauf in [`nachweis/`](nachweis/); gemessen ist nur, was dort in einer Ergebnisdatei steht. Alle Hersteller- und
Produktdaten sind erfundene Beispieldaten.

## [0.3.0] – 2026-12-10

Messlauf: [`nachweis/2026-12-10/`](nachweis/2026-12-10/) auf dem Code-Stand `d594f74`; der Tag fügt danach nur
Dokumentation, Ergebnisdateien und den Rundgang hinzu. 18 von 18 Prüfungen, 4 von 4 Pässen unverändert angekommen,
Gaia-X 0 Meldungen, Dataspace Protocol TCK 48 von 65 (0.2.0: 9 von 65), 28 Python-, 3 Integrations-, 4 PHPUnit- und 4
JUnit-Tests grün; Argo CD „Synced/Healthy“.

### Neu

- **Katalog: Registrieren und Suchen über DCP.** Der Hersteller meldet sich mit dem Mitgliedsnachweis aus seiner
  Construct-X-Wallet beim Construct-X-Katalog an und registriert sein Dienstangebot (Gaia-X-Selbstbeschreibung, HTTP
  201); der Elektrobetrieb findet es per SPARQL-Suche (1 Treffer). Ohne Mitgliedsnachweis gibt es weder Registrieren
  noch Suche (HTTP 401). Dafür ein zehnter Schalter im Testbed-Patch (`fc.compat.vc-jose-typ`): Der Katalog erkennt
  ein VC-2.0-JWT ohne Kopf `typ` am Inhalt; Signaturen und alle übrigen Prüfungen bleiben.
- **Produktdaten aus BMEcat mit ETIM-Merkmalen:** [`wandler/bmecat.py`](wandler/bmecat.py) liest einen Katalog im
  Aufbau von BMEcat 2005 mit ETIM-11.0-Klassen und -Merkmalen und erzeugt daraus dieselben Verwaltungsschalen,
  Teilmodelle und dasselbe RDF wie aus der Datenbank. Beispielkatalog
  [`daten/bmecat/`](daten/bmecat/kabel-beispiel.xml) mit denselben fünf erfundenen Artikeln. Neue Prüfung im Ablauf: 5
  von 5 Artikeln, 99 von 99 Merkmalen abgebildet, Feld für Feld gleich wie aus der Datenbank (144 Felder), 4 von 4
  freigegebenen Verwaltungsschalen gleich wie im Dienst. 8 neue Tests.
- **Vorbereitung für das Dataspace Protocol TCK** ([`edc-tck/`](edc-tck/HERKUNFT.md), aus Eclipse EDC v0.18.2
  übernommen und angepasst): Testdaten und Vereinbarungen mit festen Kennungen, Wächter für die Schritte je Testfall
  und Auslöse-Endpunkte für die Tests mit dem Konnektor als Verbraucher. Anders als im Testaufbau von EDC selbst
  bleibt die Anmeldung über DCP mit Mitgliedsnachweis an, und die echte Data Plane arbeitet mit. Nur während
  `datenraum/start.sh tck` eingeschaltet. Ergebnis: 48 von 65 statt 9 von 65 (Übertragung als Anbieter und als
  Verbraucher je 14 von 15, Verhandlung als Verbraucher 11 von 16).
- **Ausrollen mit Argo CD:** Argo CD v3.6.6 (Kern-Installation, Prüfsumme) rollt den Dienst über eine Application aus
  dem Helm-Chart aus ([`deploy/argocd/`](deploy/argocd/application.yaml), eigenes AppProject); neuer CI-Job, das
  Release wartet auf ihn. Lokal gemessen: Application „Synced/Healthy“ nach 4 s, 4 freigegebene Pässe abgefragt. Auf
  dem Messrechner reichen die inotify-Instanzen (128 je Benutzer) für kind nur bei gestopptem Datenraum; der Messlauf
  rollt darum zuerst mit Argo CD aus und startet dann den Datenraum.
- **Wallet-Tausch versucht:** `datenraum/start.sh wallettausch` setzt den `ssi-dim-wallet-stub` (Construct-X-Fork, aus
  den Quellen gebaut) als Wallet des Elektrobetriebs ein und hält jeden Schritt fest; Ergebnis unten unter „Nicht
  drin“.

### Geändert

- Gaia-X-Selbstbeschreibung: Die Anschrift hat eine eigene Kennung; der Katalog nimmt keine leeren Knoten an.
- `bau/upstream-bauen.sh` baut zusätzlich die TCK-Vorbereitung in die Control Plane ein (prüft die Klasse im Jar) und
  den Wallet-Stub; `datenraum/start.sh tck` startet die Control Plane des Herstellers für den Lauf mit der
  TCK-Vorbereitung neu und danach wieder ohne.

### Nicht drin

- **TCK: 17 von 65 Tests bestehen nicht.** Katalogantwort weicht vom DSP-Schema ab (1); als Anbieter kein eigenes
  Angebot, weil EDC 0.18.2 für diese Nachricht keinen Scope bildet und die Wallet ohne Scope kein DCP-Token ausstellt
  (9); als Verbraucher lehnt der Konnektor die Vereinbarung des TCK ab, weil das TCK sich dort fest `TCK_PARTICIPANT`
  nennt, über DCP aber mit der DID des Elektrobetriebs anfragt (5); Pausieren und Fortsetzen einer Übertragung mit
  echter Data Plane (2, Ursache nicht untersucht). Je Test mit Grund in `dsp-tck.json`.
- **Wallet nicht tauschbar:** Der `ssi-dim-wallet-stub` liefert DID-Dokument, Zugangstoken und SI-Token, aber keinen
  Mitgliedsnachweis an den Hersteller (3 von 5 Schritten): Er nimmt laut Quelltext nur Tokens seiner eigenen Identitäten an
  (HTTP 500), erwartet Kurznamen als Nachweistyp (eine IRI trennt er am Doppelpunkt: HTTP 400), stellt nur eigene Catena-X-Nachweise ohne Rolle aus und kann keinen
  Nachweis eines fremden Ausstellers ablegen (HTTP 404). Der Konnektor des Betriebs ist darum nicht umgestellt.
- Katalog weiterhin nur mit zehn Anpassungen für das Testbed; die Selbstbeschreibung liegt dort als Klartext-RDF,
  nicht signiert. Ein Mitgliedsnachweis als VC 1.1 bleibt für den Katalog unlesbar.
- Policy Hub: Zugangsrichtlinien weiterhin mit Aktion `odrl:use` statt `access` (wie in 0.2.0).
- BMEcat: nicht gegen das XSD der Spezifikation geprüft; Werte von ETIM-Auswahlmerkmalen als Klartext statt
  Wertkennung (Platzhalter).
- Weiterhin: Beispieldaten erfunden, Rollen aus der Entwickler-Bestätigung des Testbeds, Gaia-X nur als Form geprüft
  (kein Compliance-Dienst), Normen EN 18216 bis 18222 lagen nicht vor.

## [0.2.0] – 2026-12-10

Messlauf: [`nachweis/2026-12-09/`](nachweis/2026-12-09/) auf dem Code-Stand `1246cf6`; der Tag (`b258bd0`) fügt danach
Dokumentation, Ergebnisdateien, den neu aufgenommenen Rundgang und zwei Änderungen an der CI hinzu (feste Verweise in
den Release-Notizen, SBOM ohne E-Mail-Adressen); der Code des Datenraums ist derselbe. 15 von 15 Prüfungen, 4 von 4 Pässen
unverändert angekommen, Gaia-X 0 Meldungen, 20 Python-, 3 Integrations-, 4 PHPUnit- und 4 JUnit-Tests grün.

### Neu

- **Policy Hub (Construct-X, `policy-hub` @ `049e8da`) im Datenraum:** Die vier Richtlinien des Herstellers (Zugang
  für Mitglieder, Vertrag für Fachbetriebe, Zugang und Vertrag nur für Prüfstellen) werden im Policy Hub angelegt, dort
  als ODRL abgerufen und so in den Konnektor übernommen. Der Ablauf vergleicht danach, was der Konnektor gespeichert
  hat, mit dem ODRL des Policy Hub. Die Gegenproben (Mitglied ohne Fachbetriebs-Rolle, verborgenes Angebot) laufen
  jetzt gegen diese Richtlinien.
- **Katalog (Construct-X `registry` @ `922a952`, Federated Catalogue von Eclipse XFSC) im Testbed:** aus den Quellen
  gebaut, mit Graphspeicher, eigener DID und Anmeldung über DCP mit dem Mitgliedsnachweis aus der Wallet. Was davon
  gelingt und was nicht, steht unten unter „Nicht drin“ und je Lauf in `katalog.json` und `katalog-log.txt`.
- **Dataspace Protocol TCK (Eclipse Dataspace TCK `dsp-tck` v1.0.3) gegen den Konnektor des Herstellers:**
  `datenraum/start.sh tck`, Ergebnis je Test und Testgruppe in `dsp-tck.json`.
- **Mitgliedsnachweise als VC 2.0 (VC-JOSE):** Aussteller, Wallets und Konnektoren arbeiten damit; VC 1.1 (JWT) bleibt
  wählbar (`NACHWEIS_FORMAT=VC1_0_JWT`).
- **Lieferkette in der CI:** SBOM (CycloneDX, ohne E-Mail-Adressen der Paketautoren) des Dienst-Images, Herkunftsnachweis (SLSA Build Provenance) und
  SBOM-Bescheinigung, beide keyless über Sigstore signiert und bei GitHub abgelegt; Schwachstellen-Scan des Images
  (Trivy). Releases entstehen aus einem Tag `v*` mit Image-Archiv, SBOM und diesem Abschnitt.
- **Barrierefreiheit:** axe-core prüft in der CI jede Seite der Oberfläche (Übersicht, Ablauf, jeder Pass) gegen
  WCAG 2.2 A/AA, Ergebnis als `barrierefreiheit.json`: 0 Verstöße auf 7 Seiten.
- Unit-Tests für den Vergleich der Richtlinien (Policy Hub und Konnektor).

### Geändert

- **Keine offenen Ports mehr:** Ein `!reset` im gemeinsamen YAML-Anker setzte die Ports der Testbed-Dienste nach dem
  Zusammenführen nicht zurück (Docker Compose 2.30, gesehen am 09.12.2026 mit `docker compose config`); Konnektoren,
  Wallets und der Vault des Testbeds waren damit auf allen Schnittstellen des Rechners erreichbar. Jetzt setzt jeder
  Dienst seine Ports selbst zurück, und `datenraum/start.sh` bricht ab, wenn außer der Oberfläche auf 127.0.0.1
  irgendein Port offen wäre.
- Zugangsrichtlinien: Der Policy Hub erzeugt die Catena-X-Aktion `access`; der Construct-X-Konnektor (`79dc21c`) ordnet
  sie keinem Bereich zu und lehnt sie ab (HTTP 400). Der Ablauf setzt dann nur die Aktion auf `odrl:use`, die
  Bedingungen bleiben unverändert; beides steht in `ablauf.json`.

### Nicht drin

- **Katalog: Registrieren und Suchen sind nicht gezeigt.** Der Katalog nimmt das DCP-Token aus der Construct-X-Wallet
  an, holt den Mitgliedsnachweis aus ihr und lehnt ihn dann ab: Er erkennt ein VC-2.0-JWT nur am Kopf `typ`
  (`vp+jwt`), den die Wallet nicht setzt; einen Nachweis als VC 1.1 liest er gar nicht. Bis dahin waren acht
  Anpassungen am Katalog nötig ([`bau/katalog-testbed.patch`](bau/katalog-testbed.patch), jede hinter einem Schalter).
  Anfragen ohne Mitgliedsnachweis weist der Katalog ab (HTTP 401).
- **TCK: 9 von 65 Tests bestehen** (Metadaten 1 von 1, Katalog 2 von 3, Vertragsverhandlung als Anbieter 6 von 15).
  Nicht bestanden: Katalogantwort weicht vom DSP-Schema ab (1), kein eigenes Angebot des Konnektors (9), Übertragung
  ohne vorab angelegte Vereinbarungen (15), Konnektor als Verbraucher ohne Auslöse-Endpunkt (31).
- Austauschbarkeit der Wallet (z. B. `ssi-dim-wallet-stub` statt Construct-X-Wallet) ist nicht gezeigt.
- Weiterhin: Beispieldaten erfunden, Rollen aus der Entwickler-Bestätigung des Testbeds, Gaia-X nur als Form geprüft
  (kein Compliance-Dienst), Normen EN 18216 bis 18222 lagen nicht vor.

## [0.1.0] – 2026-12-08

Erster öffentlicher Stand (Commit `83f1c93`, ohne Tag), Messlauf [`nachweis/2026-12-08-2/`](nachweis/2026-12-08-2/):
Produktpässe (AAS nach IDTA, RDF nach Construct-X) aus einer MariaDB, direkt oder über einen REST-Adapter in PHP,
geprüft (aas-core3.0, SHACL, eigene Regeln), nur geprüfte Pässe über Construct-X-Konnektor (mit eigener
EDC-Erweiterung) und -Wallet geteilt, did:web, Mitgliedsnachweis mit Rolle, ABAC, DSP, Data Plane,
Gaia-X-Selbstbeschreibung gegen die offiziellen Formen geprüft; 13 von 13 Prüfungen, Helm-Chart, CI mit Tests,
Geheimnis- und Schwachstellen-Scan.
