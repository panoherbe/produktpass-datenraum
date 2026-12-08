<?php

// Einstieg für den Webserver (im Prototyp der eingebaute PHP-Server; in einer Plattform ebenso Apache oder PHP-FPM).

declare(strict_types=1);

require __DIR__ . '/../src/Stammdaten.php';
require __DIR__ . '/../src/Api.php';

use Produktpass\Adapter\Api;
use Produktpass\Adapter\Stammdaten;

try {
    [$status, $inhalt] = Api::antwort(
        $_SERVER['REQUEST_METHOD'] ?? 'GET',
        rawurldecode((string) parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH)),
        static fn (): Stammdaten => Stammdaten::ausUmgebung(),
    );
} catch (Throwable $fehler) {
    error_log('adapter-php: ' . $fehler->getMessage());
    [$status, $inhalt] = [503, ['fehler' => 'Bestandsdatenbank nicht erreichbar']];
}

http_response_code($status);
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
echo json_encode($inhalt, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR);
