# REST-Adapter der Bestandsplattform: PHP 8.4 mit PDO MySQL, liest die Stammdaten mit einem nur lesenden
# Datenbankbenutzer und gibt sie als JSON aus. Keine Abhängigkeiten außer PHP selbst. Stufen:
#   basis     PHP mit pdo_mysql (feste Version)
#   pruefung  PHP-Lint und PHPUnit (PHAR in fester Version, Prüfsumme): docker build --target pruefung adapter-php
#   laufzeit  nur src/ und public/, ohne Testwerkzeuge, als Benutzer www-data
FROM php:8.4.28-cli-alpine3.24 AS basis
RUN docker-php-ext-install pdo_mysql
WORKDIR /app

FROM basis AS pruefung
ARG PHPUNIT=13.5.1
ARG PHPUNIT_SHA256=930eb38d4bb54e80839a06dd98686e867d809cf4a8a36ed96657c63554728cdb
RUN curl -fsSL -o /usr/local/bin/phpunit "https://phar.phpunit.de/phpunit-${PHPUNIT}.phar" \
 && echo "${PHPUNIT_SHA256}  /usr/local/bin/phpunit" | sha256sum -c - \
 && chmod +x /usr/local/bin/phpunit
COPY phpunit.xml ./
COPY src ./src
COPY public ./public
COPY tests ./tests
RUN find src public tests -name '*.php' -print0 | xargs -0 -n1 php -l \
 && phpunit

FROM basis AS laufzeit
COPY src ./src
COPY public ./public
ENV PHP_CLI_SERVER_WORKERS=4
USER www-data
EXPOSE 8080
HEALTHCHECK --interval=3s --timeout=3s --retries=20 \
  CMD ["php", "-r", "exit(@file_get_contents('http://127.0.0.1:8080/gesund') === false ? 1 : 0);"]
CMD ["php", "-S", "0.0.0.0:8080", "public/index.php"]
