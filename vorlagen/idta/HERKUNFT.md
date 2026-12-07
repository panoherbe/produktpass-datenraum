# Herkunft der IDTA-Vorlagen

Unverändert übernommen aus [admin-shell-io/submodel-templates](https://github.com/admin-shell-io/submodel-templates),
Ordner `published/`, Stand `main` = `5285185b1ef9` (29.10.2026). Herausgeber: Industrial Digital Twin Association
(IDTA). Lizenz: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Nur umbenannt (ohne Leerzeichen).

| Datei hier | Vorlage | SHA-256 |
|---|---|---|
| `IDTA-02099-1-0-2_DppMetadata.json` | IDTA 02099-1 Digital Product Passport – Part 1, Version 1.0.2 | `45d3f5ee78f6…` |
| `IDTA-02006-3-0-3_DigitalNameplate.json` | IDTA 02006-3-0 Digital Nameplate, Version 3.0.3 | `79dd7e957964…` |
| `IDTA-02023-1-0-3_CarbonFootprint.json` | IDTA 02023-1-0 Carbon Footprint, Version 1.0.3 | `8436dcfbf92f…` |
| `IDTA-02002-1-0-4_ContactInformation.json` | IDTA 02002-1-0 Contact Information, Version 1.0.4 (für die Anschrift im Typenschild) | `9b5ceca6c156…` |

Der Wandler (`wandler/vorlagen.py`) liest diese Dateien, setzt die Werte und entfernt leere optionale Elemente.
Kennungen (semanticId, IRDI) kommen damit immer aus der Vorlage, nie aus unserem Code.
