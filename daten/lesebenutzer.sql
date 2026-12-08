-- Benutzer für den REST-Adapter der Bestandsplattform (adapter-php/): darf die Stammdaten nur lesen.
-- Das Passwort gilt nur im lokalen Testnetz des Datenraums (keine Ports nach außen).
CREATE USER 'adapter_lesen'@'%' IDENTIFIED BY 'nur-lokal-im-testnetz-lesen';
GRANT SELECT ON bestand.artikel TO 'adapter_lesen'@'%';
GRANT SELECT ON bestand.hersteller TO 'adapter_lesen'@'%';
