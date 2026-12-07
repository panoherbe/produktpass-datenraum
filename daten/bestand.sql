-- Bestandsdatenbank eines Kabelherstellers, wie sie in einer gewachsenen PHP/MySQL-Plattform liegen könnte.
-- ALLE DATEN SIND ERFUNDEN (Beispieldaten): Hersteller, Anschrift, Nummern, Werte des CO2-Fußabdrucks.
-- Fachlich angelehnt an Installationskabel als Bauprodukte nach Bauproduktenverordnung und EN 50575
-- (Brandverhaltensklassen nach EN 13501-6). Artikel 5 enthält mit Absicht einen Fehler (eingespielt, simuliert),
-- damit die Prüfung zeigt, dass sie ihn findet.

SET NAMES utf8mb4;

CREATE TABLE hersteller (
  id            INT PRIMARY KEY,
  name          VARCHAR(120) NOT NULL,
  strasse       VARCHAR(120) NOT NULL,
  hausnummer    VARCHAR(10)  NOT NULL,
  plz           VARCHAR(10)  NOT NULL,
  ort           VARCHAR(80)  NOT NULL,
  land          CHAR(3)      NOT NULL,   -- ISO 3166-1 alpha-3
  bundesland    VARCHAR(6)   NOT NULL,   -- ISO 3166-2
  web           VARCHAR(120) NOT NULL
) DEFAULT CHARSET=utf8mb4;

INSERT INTO hersteller VALUES
  (1, 'Musterkabelwerk GmbH (Beispiel)', 'Kupferweg', '7', '59000', 'Musterstadt', 'DEU', 'DE-NW',
   'https://hersteller.example');

CREATE TABLE artikel (
  artikelnummer        VARCHAR(32)  PRIMARY KEY,
  gtin                 CHAR(13)     NOT NULL,
  bezeichnung          VARCHAR(120) NOT NULL,
  produktfamilie       VARCHAR(80)  NOT NULL,
  typ                  VARCHAR(40)  NOT NULL,
  norm                 VARCHAR(40)  NOT NULL,
  verwendungszweck     VARCHAR(200) NOT NULL,
  brandklasse          VARCHAR(4)   NOT NULL,   -- Aca, B1ca, B2ca, Cca, Dca, Eca, Fca
  rauch                VARCHAR(3)   NULL,       -- s1, s1a, s1b, s2, s3
  tropfen              VARCHAR(2)   NULL,       -- d0, d1, d2
  aciditaet            VARCHAR(2)   NULL,       -- a1, a2, a3
  avcp                 VARCHAR(2)   NOT NULL,   -- System zur Bewertung und Überprüfung der Leistungsbeständigkeit
  notifizierte_stelle  VARCHAR(20)  NULL,
  dop_nummer           VARCHAR(32)  NOT NULL,   -- Nummer der Leistungserklärung
  dop_datum            DATE         NOT NULL,
  aderzahl             INT          NOT NULL,
  querschnitt_mm2      DECIMAL(6,2) NOT NULL,
  nennspannung         VARCHAR(16)  NOT NULL,
  leiter               VARCHAR(8)   NOT NULL,
  halogenfrei          BOOLEAN      NOT NULL,
  aussendurchmesser_mm DECIMAL(5,2) NOT NULL,
  gewicht_kg_km        DECIMAL(7,1) NOT NULL,
  pcf_kg_co2e_100m     DECIMAL(8,3) NOT NULL,   -- CO2-Fußabdruck je 100 m, Lebenszyklus A1-A3 (erfunden)
  ursprungsland        CHAR(2)      NOT NULL,
  baujahr              INT          NOT NULL,
  geaendert            DATETIME     NOT NULL,
  hersteller_id        INT          NOT NULL REFERENCES hersteller(id)
) DEFAULT CHARSET=utf8mb4;

INSERT INTO artikel VALUES
  ('MK-NYMJ-3X15', '4012345000016', 'NYM-J 3x1,5 mm²', 'Mantelleitungen', 'NYM-J', 'EN 50575:2014+A1:2016',
   'Stromversorgung in Gebäuden und anderen Bauwerken mit Anforderungen an das Brandverhalten',
   'Eca', NULL, NULL, NULL, '3', '0000', 'LE-2026-0101', '2026-03-02',
   3, 1.50, '300/500 V', 'Cu', FALSE, 8.60, 125.0, 14.200, 'DE', 2026, '2026-11-20 09:12:00', 1),
  ('MK-NHXMH-3X25', '4012345000023', 'NHXMH-J 3x2,5 mm²', 'Halogenfreie Mantelleitungen', 'NHXMH-J',
   'EN 50575:2014+A1:2016',
   'Stromversorgung in Gebäuden und anderen Bauwerken mit Anforderungen an das Brandverhalten',
   'Cca', 's1', 'd1', 'a1', '1+', '0000', 'LE-2026-0102', '2026-03-02',
   3, 2.50, '300/500 V', 'Cu', TRUE, 10.20, 175.0, 21.900, 'DE', 2026, '2026-11-20 09:12:00', 1),
  ('MK-CAT7-4X2', '4012345000030', 'Datenkabel S/FTP Cat.7 4x2xAWG23', 'Datenkabel', 'S/FTP Cat.7',
   'EN 50575:2014+A1:2016',
   'Datenübertragung in Gebäuden und anderen Bauwerken mit Anforderungen an das Brandverhalten',
   'Dca', 's2', 'd2', 'a1', '3', '0000', 'LE-2026-0103', '2026-04-15',
   8, 0.25, '72 V', 'Cu', TRUE, 7.40, 62.0, 8.700, 'DE', 2026, '2026-11-24 14:40:00', 1),
  ('MK-H07Z1-1X6', '4012345000047', 'H07Z1-K 1x6 mm²', 'Halogenfreie Aderleitungen', 'H07Z1-K',
   'EN 50575:2014+A1:2016',
   'Stromversorgung in Gebäuden und anderen Bauwerken mit Anforderungen an das Brandverhalten',
   'Cca', 's1b', 'd1', 'a1', '1+', '0000', 'LE-2026-0104', '2026-05-11',
   1, 6.00, '450/750 V', 'Cu', TRUE, 5.30, 72.0, 9.600, 'DE', 2026, '2026-11-24 14:40:00', 1),
  -- Eingespielter Fehler (simuliert): Klasse Eca hat keine Zusatzklassen, und System 1+ passt nicht zu Eca.
  ('MK-NYMJ-5X25', '4012345000054', 'NYM-J 5x2,5 mm²', 'Mantelleitungen', 'NYM-J', 'EN 50575:2014+A1:2016',
   'Stromversorgung in Gebäuden und anderen Bauwerken mit Anforderungen an das Brandverhalten',
   'Eca', 's1', NULL, NULL, '1+', '0000', 'LE-2026-0105', '2026-06-01',
   5, 2.50, '300/500 V', 'Cu', FALSE, 11.20, 260.0, 29.400, 'DE', 2026, '2026-12-01 08:05:00', 1);
