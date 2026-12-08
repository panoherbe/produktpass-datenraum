package com.panoherbe.produktpass.edc;

import jakarta.json.Json;
import jakarta.json.JsonObject;
import org.eclipse.edc.jsonld.TitaniumJsonLd;
import org.eclipse.edc.spi.monitor.Monitor;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Datenangebote so, wie der Ablauf sie an die Management-API schickt, erweitert wie dort (JSON-LD, Titanium). */
class PruefstatusValidatorTest {

    private final TitaniumJsonLd jsonLd = new TitaniumJsonLd(new Monitor() { });
    private final PruefstatusValidator validator = new PruefstatusValidator();

    private JsonObject angebot(String pruefstatus) {
        var eigenschaften = Json.createObjectBuilder()
                .add("name", "Digitaler Produktpass NYM-J 5x2,5 mm²").add("contenttype", "application/json");
        if (pruefstatus != null) {
            eigenschaften.add("pruefstatus", pruefstatus);
        }
        var kompakt = Json.createObjectBuilder()
                .add("@context", Json.createObjectBuilder().add("@vocab", "https://w3id.org/edc/v0.0.1/ns/"))
                .add("@id", "produktpass-mk-nymj-5x25")
                .add("properties", eigenschaften)
                .add("dataAddress", Json.createObjectBuilder().add("type", "HttpData")
                        .add("baseUrl", "http://produktpass-dienst:8000/aas/mk-nymj-5x25"))
                .build();
        return jsonLd.expand(kompakt).orElseThrow(f -> new AssertionError(f.getFailureDetail()));
    }

    @Test
    void freigegebenerPassWirdAngenommen() {
        var angebot = angebot("freigegeben");
        assertEquals("freigegeben", PruefstatusValidator.pruefstatus(angebot));
        assertTrue(validator.validate(angebot).succeeded());
    }

    @Test
    void gesperrterPassWirdAbgewiesen() {
        var ergebnis = validator.validate(angebot("gesperrt"));
        assertTrue(ergebnis.failed());
        assertTrue(ergebnis.getFailureDetail().contains("mit Prüfstatus 'gesperrt' abgewiesen"),
                ergebnis.getFailureDetail());
    }

    @Test
    void angebotOhnePruefstatusWirdAbgewiesen() {
        assertTrue(validator.validate(angebot(null)).failed());
        assertTrue(validator.validate(Json.createObjectBuilder().add("@id", "ohne-eigenschaften").build()).failed());
    }

    @Test
    void grossschreibungOderLeerzeichenGeltenNicht() {
        assertTrue(validator.validate(angebot("Freigegeben")).failed());
        assertTrue(validator.validate(angebot("freigegeben ")).failed());
    }
}
