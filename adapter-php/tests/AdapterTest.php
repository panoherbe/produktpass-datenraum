<?php

declare(strict_types=1);

namespace Produktpass\Adapter\Tests;

use PDO;
use PHPUnit\Framework\TestCase;
use Produktpass\Adapter\Api;
use Produktpass\Adapter\Stammdaten;

/**
 * Ohne MySQL: dieselben Spalten wie daten/bestand.sql in SQLite, Werte als Text wie aus MySQL. Der Abgleich mit der
 * echten Datenbank läuft im Ablauf und in der CI (tests/test_adapter_php.py).
 */
final class AdapterTest extends TestCase
{
    private Stammdaten $quelle;

    protected function setUp(): void
    {
        $db = new PDO('sqlite::memory:', options: [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
        $db->exec('CREATE TABLE hersteller (' . implode(', ', array_keys(Stammdaten::HERSTELLER)) . ')');
        $db->exec('CREATE TABLE artikel (' . implode(', ', array_keys(Stammdaten::ARTIKEL)) . ')');
        $db->exec("INSERT INTO hersteller VALUES ('1', 'Beispielwerk GmbH (Beispiel)', 'Kupferweg', '7', '59000',
            'Musterstadt', 'DEU', 'DE-NW', 'https://hersteller.example')");
        $platzhalter = implode(', ', array_fill(0, count(Stammdaten::ARTIKEL), '?'));
        $einfuegen = $db->prepare("INSERT INTO artikel VALUES ($platzhalter)");
        // erfundene Beispielartikel: einer ohne Zusatzklassen (NULL), einer mit allen Angaben
        $einfuegen->execute(['MK-NYMJ-3X15', '4012345000016', 'NYM-J 3x1,5 mm²', 'Mantelleitungen', 'NYM-J',
            'EN 50575:2014+A1:2016', 'Stromversorgung', 'Eca', null, null, null, '3', '0000', 'LE-2026-0101',
            '2026-03-02', '3', '1.50', '300/500 V', 'Cu', '0', '8.60', '125.0', '14.200', 'DE', '2026',
            '2026-11-20 09:12:00', '1']);
        $einfuegen->execute(['MK-NHXMH-3X25', '4012345000023', 'NHXMH-J 3x2,5 mm²', 'Halogenfreie Mantelleitungen',
            'NHXMH-J', 'EN 50575:2014+A1:2016', 'Stromversorgung', 'Cca', 's1', 'd1', 'a1', '1+', '0000',
            'LE-2026-0102', '2026-03-02', '3', '2.50', '300/500 V', 'Cu', '1', '10.20', '175.0', '21.900', 'DE',
            '2026', '2026-11-20 09:12:00', '1']);
        $this->quelle = new Stammdaten($db);
    }

    private function anfrage(string $methode, string $pfad): array
    {
        return Api::antwort($methode, $pfad, fn (): Stammdaten => $this->quelle);
    }

    public function testAlleArtikelMitFestenTypen(): void
    {
        [$status, $artikel] = $this->anfrage('GET', '/api/artikel');

        self::assertSame(200, $status);
        self::assertSame(['MK-NHXMH-3X25', 'MK-NYMJ-3X15'], array_column($artikel, 'artikelnummer'));
        self::assertSame([...array_keys(Stammdaten::ARTIKEL), 'hersteller'], array_keys($artikel[0]));
        self::assertSame(array_keys(Stammdaten::HERSTELLER), array_keys($artikel[0]['hersteller']));
        $eca = $artikel[1];
        self::assertSame(3, $eca['aderzahl']);
        self::assertSame('1.50', $eca['querschnitt_mm2']);
        self::assertSame('14.200', $eca['pcf_kg_co2e_100m']);
        self::assertFalse($eca['halogenfrei']);
        self::assertTrue($artikel[0]['halogenfrei']);
        self::assertNull($eca['rauch']);
        self::assertSame('2026-03-02', $eca['dop_datum']);
        self::assertSame('2026-11-20T09:12:00', $eca['geaendert']);
        self::assertSame(1, $eca['hersteller']['id']);
    }

    public function testEinArtikelUndUnbekannteNummer(): void
    {
        [$status, $artikel] = $this->anfrage('GET', '/api/artikel/MK-NHXMH-3X25');
        self::assertSame(200, $status);
        self::assertSame('Cca', $artikel['brandklasse']);
        self::assertSame(404, $this->anfrage('GET', '/api/artikel/MK-GIBT-ES-NICHT')[0]);
        self::assertSame(404, $this->anfrage('GET', '/api/artikel/../hersteller')[0]);
    }

    public function testNurLesend(): void
    {
        foreach (['POST', 'PUT', 'PATCH', 'DELETE'] as $methode) {
            self::assertSame(405, $this->anfrage($methode, '/api/artikel')[0], $methode);
        }
        self::assertSame([200, ['gesund' => true]], $this->anfrage('GET', '/gesund'));
    }

    public function testFehlendeSpalteIstEinFehler(): void
    {
        $this->expectException(\UnexpectedValueException::class);
        Stammdaten::typisiert(['id' => '1'], Stammdaten::HERSTELLER);
    }
}
