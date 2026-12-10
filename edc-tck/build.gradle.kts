// Vorbereitung des Konnektors für das Dataspace Protocol TCK (Eclipse Dataspace TCK): Testdaten, Wächter für die
// Abläufe, die das TCK je Testfall erwartet, und Auslöse-Endpunkte für die Tests mit dem Konnektor als Verbraucher.
// Übernommen aus Eclipse EDC (system-tests/tck/tck-extension, Stand v0.18.2, Apache-2.0) und angepasst, siehe
// HERKUNFT.md. bau/erweiterung-einhaengen.sh hängt diesen Ordner in constructx-edc ein; wirksam nur mit
// produktpass.tck.vorbereitung=true, das datenraum/start.sh tck nur für den Lauf des TCK setzt.
plugins {
    `java-library`
}

val edcVersion = project.property("con-x-edcVersion") as String

dependencies {
    implementation("org.eclipse.edc:core-spi:${edcVersion}")
    implementation("org.eclipse.edc:transaction-spi:${edcVersion}")
    implementation("org.eclipse.edc:contract-spi:${edcVersion}")
    implementation("org.eclipse.edc:asset-spi:${edcVersion}")
    implementation("org.eclipse.edc:control-plane-spi:${edcVersion}")
    implementation("org.eclipse.edc:web-spi:${edcVersion}")
    implementation("org.eclipse.edc:participant-context-single-spi:${edcVersion}")
    implementation(libs.jakarta.rsApi)
}
