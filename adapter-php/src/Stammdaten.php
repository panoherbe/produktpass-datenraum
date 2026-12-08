<?php

declare(strict_types=1);

namespace Produktpass\Adapter;

use PDO;

/**
 * Stammdaten der Bestandsplattform, nur lesend: Artikel mit ihrem Hersteller.
 *
 * Genau die Felder, die der Produktpass-Dienst sonst direkt aus der Datenbank liest (wandler/quelle.py), mit festen
 * JSON-Typen: Dezimalzahlen als Text (exakt, z. B. "1.50"), Datum als JJJJ-MM-TT, Zeitpunkt als JJJJ-MM-TTThh:mm:ss,
 * leere Spalten als null.
 */
final class Stammdaten
{
    /** Spalten der Tabelle artikel und ihr JSON-Typ. */
    public const array ARTIKEL = [
        'artikelnummer' => 'text', 'gtin' => 'text', 'bezeichnung' => 'text', 'produktfamilie' => 'text',
        'typ' => 'text', 'norm' => 'text', 'verwendungszweck' => 'text', 'brandklasse' => 'text',
        'rauch' => 'text', 'tropfen' => 'text', 'aciditaet' => 'text', 'avcp' => 'text',
        'notifizierte_stelle' => 'text', 'dop_nummer' => 'text', 'dop_datum' => 'datum', 'aderzahl' => 'ganz',
        'querschnitt_mm2' => 'dezimal', 'nennspannung' => 'text', 'leiter' => 'text', 'halogenfrei' => 'wahr',
        'aussendurchmesser_mm' => 'dezimal', 'gewicht_kg_km' => 'dezimal', 'pcf_kg_co2e_100m' => 'dezimal',
        'ursprungsland' => 'text', 'baujahr' => 'ganz', 'geaendert' => 'zeit', 'hersteller_id' => 'ganz',
    ];

    /** Spalten der Tabelle hersteller und ihr JSON-Typ. */
    public const array HERSTELLER = [
        'id' => 'ganz', 'name' => 'text', 'strasse' => 'text', 'hausnummer' => 'text', 'plz' => 'text',
        'ort' => 'text', 'land' => 'text', 'bundesland' => 'text', 'web' => 'text',
    ];

    public function __construct(private readonly PDO $db)
    {
    }

    /** Verbindung aus der Umgebung: BESTAND_HOST, BESTAND_PORT, BESTAND_DB, BESTAND_BENUTZER, BESTAND_PASSWORT. */
    public static function ausUmgebung(): self
    {
        $env = static fn (string $name, string $vorgabe): string => getenv($name) ?: $vorgabe;
        $dsn = sprintf('mysql:host=%s;port=%d;dbname=%s;charset=utf8mb4', $env('BESTAND_HOST', 'bestand-db'),
            (int) $env('BESTAND_PORT', '3306'), $env('BESTAND_DB', 'bestand'));

        return new self(new PDO($dsn, $env('BESTAND_BENUTZER', 'adapter_lesen'), $env('BESTAND_PASSWORT', ''), [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES => false,
        ]));
    }

    /** @return list<array<string, mixed>> alle Artikel, sortiert nach Artikelnummer, je mit ihrem Hersteller */
    public function alle(): array
    {
        return $this->mitHersteller($this->db->query($this->artikelSql())->fetchAll(PDO::FETCH_ASSOC));
    }

    /** @return array<string, mixed>|null ein Artikel nach Artikelnummer */
    public function eins(string $artikelnummer): ?array
    {
        $abfrage = $this->db->prepare($this->artikelSql('WHERE artikelnummer = ?'));
        $abfrage->execute([$artikelnummer]);

        return $this->mitHersteller($abfrage->fetchAll(PDO::FETCH_ASSOC))[0] ?? null;
    }

    public function erreichbar(): bool
    {
        return $this->db->query('SELECT 1')->fetchColumn() !== false;
    }

    /**
     * Eine Zeile mit festen JSON-Typen. Eine fehlende Spalte ist ein Fehler, keine stille Lücke.
     *
     * @param array<string, mixed> $zeile
     * @param array<string, string> $spalten
     * @return array<string, mixed>
     */
    public static function typisiert(array $zeile, array $spalten): array
    {
        $aus = [];
        foreach ($spalten as $name => $typ) {
            if (!array_key_exists($name, $zeile)) {
                throw new \UnexpectedValueException("Spalte $name fehlt");
            }
            $aus[$name] = self::wert($zeile[$name], $typ);
        }

        return $aus;
    }

    public static function wert(mixed $roh, string $typ): string|int|bool|null
    {
        if ($roh === null) {
            return null;
        }

        return match ($typ) {
            'text', 'dezimal' => (string) $roh,
            'ganz' => (int) $roh,
            'wahr' => (bool) (int) $roh,
            'datum' => substr((string) $roh, 0, 10),
            'zeit' => str_replace(' ', 'T', substr((string) $roh, 0, 19)),
        };
    }

    private function artikelSql(string $bedingung = ''): string
    {
        return 'SELECT ' . implode(', ', array_keys(self::ARTIKEL)) . " FROM artikel $bedingung ORDER BY artikelnummer";
    }

    /**
     * @param list<array<string, mixed>> $zeilen
     * @return list<array<string, mixed>>
     */
    private function mitHersteller(array $zeilen): array
    {
        $hersteller = [];
        $sql = 'SELECT ' . implode(', ', array_keys(self::HERSTELLER)) . ' FROM hersteller';
        foreach ($this->db->query($sql)->fetchAll(PDO::FETCH_ASSOC) as $h) {
            $hersteller[(int) $h['id']] = self::typisiert($h, self::HERSTELLER);
        }

        return array_map(static fn (array $z): array => self::typisiert($z, self::ARTIKEL) + ['hersteller' =>
            $hersteller[(int) $z['hersteller_id']] ?? throw new \UnexpectedValueException('Hersteller fehlt')], $zeilen);
    }
}
