// Eigene EDC-Erweiterung des Produktpass-Datenraums: Der Konnektor des Herstellers nimmt nur Datenangebote mit
// pruefstatus = freigegeben an. bau/erweiterung-einhaengen.sh hängt diesen Ordner in constructx-edc ein (Stand aus
// bau/upstream.env); gebaut wird gegen genau die EDC-Version, die constructx-edc dort festlegt (con-x-edcVersion).
plugins {
    `java-library`
}

val edcVersion = project.property("con-x-edcVersion") as String

dependencies {
    implementation("org.eclipse.edc:core-spi:${edcVersion}")
    implementation("org.eclipse.edc:validator-spi:${edcVersion}")
    implementation("org.eclipse.edc:asset-spi:${edcVersion}")

    testImplementation("org.eclipse.edc:json-ld-lib:${edcVersion}")   // JSON-LD erweitern wie die Management-API
    testImplementation("org.eclipse.edc:json-ld-spi:${edcVersion}")
}
