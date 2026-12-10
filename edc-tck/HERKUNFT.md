# Herkunft

Die Klassen in diesem Ordner stammen aus Eclipse EDC, Modul `system-tests/tck/tck-extension`, Stand `v0.18.2`
(<https://github.com/eclipse-edc/Connector>), Lizenz Apache-2.0. Die Kopfzeilen jeder Datei nennen die ursprünglichen
Urheber; geänderte Dateien nennen dort die Änderung.

Geändert für diesen Prototyp (10.12.2026):

- Paket `com.panoherbe.produktpass.edc.tck` statt `org.eclipse.edc.tck.dsp`.
- Alles wirkt nur mit `produktpass.tck.vorbereitung=true`. Ohne den Schalter legt die Erweiterung nichts an, öffnet keinen
  Endpunkt, und ihre Wächter greifen nie.
- Nicht übernommen: der Identitätsdienst ohne Prüfung (`NoopIdentityService`) und die Data Plane ohne Funktion. Der
  Konnektor bleibt beim TCK so, wie er im Datenraum läuft: Anmeldung über DCP mit Mitgliedsnachweis, echte Data Plane.
- Darum nennen die vorab angelegten Vereinbarungen die echten Teilnehmer (DID des Herstellers und die DID, mit deren
  Token das TCK anfragt), und der Auslöse-Endpunkt setzt für `TCK_PARTICIPANT` diese DID als Gegenseite ein.
- Die offene Vertragsdefinition des TCK gilt nur für die Testdatensätze, nie für die echten Angebote; die
  Testdatensätze tragen eine Datenadresse und den Prüfstatus „freigegeben“.
- Die vorab angelegten Vereinbarungen nennen in ihrer Richtlinie Anbieter, Verbraucher und Ziel; die echte Data Plane
  braucht sie, um eine Übertragung zu beginnen.
