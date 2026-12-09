# Laufzeit-Image des Katalogs (Construct-X registry), wie die zweite Stufe des Dockerfiles im Projekt; das Jar baut
# bau/zusatz-bauen.sh vorher mit Maven (mit Abhängigkeits-Cache).
FROM bellsoft/liberica-openjdk-alpine:25
COPY fc-service-server/target/fc-service-server-*.jar /fc-service-server.jar
RUN adduser -D -u 1000 appuser && mkdir /arbeit && chown appuser /arbeit
USER appuser
# Arbeitsordner, in den der Dienst schreiben darf (Log-Datei, Dateiablage); im Original fehlt er, dann scheitert der
# Start als appuser am Log-Ordner unter /.
WORKDIR /arbeit
ENTRYPOINT ["java", "-jar", "/fc-service-server.jar"]
