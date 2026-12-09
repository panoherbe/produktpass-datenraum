# Änderungen

Alle Versionen dieses Prototyps mit dem, was drin ist, und dem, was (noch) nicht drin ist. Jede Version hat einen
Messlauf in [`nachweis/`](nachweis/); gemessen ist nur, was dort in einer Ergebnisdatei steht. Alle Hersteller- und
Produktdaten sind erfundene Beispieldaten.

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
