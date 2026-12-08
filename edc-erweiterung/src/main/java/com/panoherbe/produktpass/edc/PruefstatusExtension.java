package com.panoherbe.produktpass.edc;

import org.eclipse.edc.runtime.metamodel.annotation.Extension;
import org.eclipse.edc.runtime.metamodel.annotation.Inject;
import org.eclipse.edc.runtime.metamodel.annotation.Setting;
import org.eclipse.edc.spi.system.ServiceExtension;
import org.eclipse.edc.spi.system.ServiceExtensionContext;
import org.eclipse.edc.validator.spi.JsonObjectValidatorRegistry;

import static org.eclipse.edc.connector.controlplane.asset.spi.domain.Asset.EDC_ASSET_TYPE;

/**
 * Nur freigegebene Datenangebote: Die Management-API des Konnektors weist jedes Datenangebot (Asset) ab, dessen
 * Eigenschaft {@code pruefstatus} nicht {@code freigegeben} ist, beim Anlegen wie beim Ändern. Die eingebauten
 * Prüfungen von EDC bleiben bestehen; diese kommt dazu.
 *
 * <p>Einschalten nur im Konnektor des Herstellers: {@code produktpass.pruefstatus.pflicht=true}
 * (als Umgebungsvariable {@code PRODUKTPASS_PRUEFSTATUS_PFLICHT=true}).
 */
@Extension(PruefstatusExtension.NAME)
public class PruefstatusExtension implements ServiceExtension {

    public static final String NAME = "Produktpass: nur freigegebene Datenangebote";

    @Setting(key = "produktpass.pruefstatus.pflicht", defaultValue = "false",
            description = "Datenangebote nur mit pruefstatus = freigegeben annehmen")
    private String pflicht;

    @Inject
    private JsonObjectValidatorRegistry validatoren;

    @Override
    public String name() {
        return NAME;
    }

    @Override
    public void initialize(ServiceExtensionContext context) {
        var monitor = context.getMonitor().withPrefix("Pruefstatus");
        if (!Boolean.parseBoolean(pflicht)) {
            monitor.info("aus: Datenangebote werden nicht auf ihren Prüfstatus geprüft");
            return;
        }
        validatoren.register(EDC_ASSET_TYPE, new PruefstatusValidator());
        monitor.info("an: Datenangebote nur mit pruefstatus = " + PruefstatusValidator.FREIGEGEBEN);
    }
}
