<?php

declare(strict_types=1);

namespace Produktpass\Adapter;

/**
 * REST-Schnittstelle des Adapters, nur lesend:
 *   GET /api/artikel                   alle Artikel mit Hersteller
 *   GET /api/artikel/{artikelnummer}   ein Artikel (404, wenn es ihn nicht gibt)
 *   GET /gesund                        Datenbank erreichbar?
 */
final class Api
{
    /**
     * Antwort auf eine Anfrage als [HTTP-Status, Inhalt]; die Datenbank wird erst verbunden, wenn sie gebraucht wird.
     *
     * @param \Closure(): Stammdaten $quelle
     * @return array{int, mixed}
     */
    public static function antwort(string $methode, string $pfad, \Closure $quelle): array
    {
        if ($methode !== 'GET' && $methode !== 'HEAD') {
            return [405, ['fehler' => 'Nur lesend: erlaubt ist GET']];
        }
        if ($pfad === '/gesund') {
            return [200, ['gesund' => $quelle()->erreichbar()]];
        }
        if ($pfad === '/api/artikel') {
            return [200, $quelle()->alle()];
        }
        if (preg_match('#^/api/artikel/([A-Za-z0-9._-]{1,32})$#', $pfad, $treffer) === 1) {
            $artikel = $quelle()->eins($treffer[1]);

            return $artikel === null ? [404, ['fehler' => 'Kein Artikel mit dieser Artikelnummer']] : [200, $artikel];
        }

        return [404, ['fehler' => 'Unbekannter Pfad', 'pfade' => ['/api/artikel', '/api/artikel/{artikelnummer}']]];
    }
}
