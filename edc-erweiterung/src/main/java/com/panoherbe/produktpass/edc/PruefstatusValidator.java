package com.panoherbe.produktpass.edc;

import jakarta.json.JsonArray;
import jakarta.json.JsonObject;
import jakarta.json.JsonString;
import jakarta.json.JsonValue;
import org.eclipse.edc.validator.spi.ValidationResult;
import org.eclipse.edc.validator.spi.Validator;

import static org.eclipse.edc.spi.constants.CoreConstants.EDC_NAMESPACE;
import static org.eclipse.edc.validator.spi.Violation.violation;

/**
 * Prüft ein Datenangebot in erweiterter JSON-LD-Form, so wie die Management-API es vor dem Anlegen prüft: Nur
 * {@code properties.pruefstatus = "freigegeben"} besteht; ein anderer Wert oder ein fehlender Prüfstatus nicht.
 */
public class PruefstatusValidator implements Validator<JsonObject> {

    public static final String EIGENSCHAFTEN = EDC_NAMESPACE + "properties";
    public static final String PRUEFSTATUS = EDC_NAMESPACE + "pruefstatus";
    public static final String FREIGEGEBEN = "freigegeben";

    @Override
    public ValidationResult validate(JsonObject angebot) {
        var status = pruefstatus(angebot);
        if (FREIGEGEBEN.equals(status)) {
            return ValidationResult.success();
        }
        var grund = status == null ? "ohne Prüfstatus" : "mit Prüfstatus '" + status + "'";
        return ValidationResult.failure(violation("Datenangebot " + grund + " abgewiesen: Der Konnektor des "
                + "Herstellers nimmt nur geprüfte Pässe an (pruefstatus = " + FREIGEGEBEN + ")",
                EIGENSCHAFTEN + "/" + PRUEFSTATUS, status));
    }

    /** Wert von properties.pruefstatus; erweitertes JSON-LD legt jeden Wert in ein Array mit {@code @value}. */
    static String pruefstatus(JsonObject angebot) {
        if (!(erstes(angebot.get(EIGENSCHAFTEN)) instanceof JsonObject eigenschaften)) {
            return null;
        }
        var wert = erstes(eigenschaften.get(PRUEFSTATUS));
        if (wert instanceof JsonObject literal) {
            wert = literal.get("@value");
        }
        return wert instanceof JsonString text ? text.getString() : null;
    }

    private static JsonValue erstes(JsonValue wert) {
        return wert instanceof JsonArray liste && !liste.isEmpty() ? liste.get(0) : wert;
    }
}
