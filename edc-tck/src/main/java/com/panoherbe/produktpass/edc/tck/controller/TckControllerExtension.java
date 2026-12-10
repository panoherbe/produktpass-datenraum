/*
 *  Copyright (c) 2025 Metaform Systems, Inc.
 *
 *  This program and the accompanying materials are made available under the
 *  terms of the Apache License, Version 2.0 which is available at
 *  https://www.apache.org/licenses/LICENSE-2.0
 *
 *  SPDX-License-Identifier: Apache-2.0
 *
 *  Contributors:
 *       Metaform Systems, Inc. - initial API and implementation
 *       Panagiotis Herbe - adapted for produktpass-datenraum (2026-12-10): endpoint only with
 *       produktpass.tck.vorbereitung=true; the TCK participant is mapped to the DID it authenticates with
 *
 */

package com.panoherbe.produktpass.edc.tck.controller;

import org.eclipse.edc.connector.controlplane.services.spi.contractnegotiation.ContractNegotiationService;
import org.eclipse.edc.connector.controlplane.services.spi.transferprocess.TransferProcessService;
import org.eclipse.edc.participantcontext.single.spi.SingleParticipantContextSupplier;
import org.eclipse.edc.runtime.metamodel.annotation.Configuration;
import org.eclipse.edc.runtime.metamodel.annotation.Inject;
import org.eclipse.edc.runtime.metamodel.annotation.Setting;
import org.eclipse.edc.runtime.metamodel.annotation.Settings;
import org.eclipse.edc.spi.monitor.Monitor;
import org.eclipse.edc.spi.system.ServiceExtension;
import org.eclipse.edc.spi.system.ServiceExtensionContext;
import org.eclipse.edc.web.spi.WebService;
import org.eclipse.edc.web.spi.configuration.PortMapping;
import org.eclipse.edc.web.spi.configuration.PortMappingRegistry;

/**
 * Bootstraps the TCK web hook.
 */
public class TckControllerExtension implements ServiceExtension {
    private static final String NAME = "DSP TCK Controller";
    private static final String CONTEXT = "tck";
    private static final String PATH = "/tck";
    private static final int PORT = 8687;

    @Inject
    private PortMappingRegistry mappingRegistry;
    @Inject
    private WebService webService;
    @Inject
    private ContractNegotiationService negotiationService;
    @Inject
    private TransferProcessService transferProcessService;
    @Inject
    private Monitor monitor;

    @Configuration
    private TckWebhookApiConfiguration apiConfiguration;

    @Setting(key = "produktpass.tck.vorbereitung", defaultValue = "false",
            description = "Seed data, guards and trigger endpoints for the Dataspace Protocol TCK")
    private String vorbereitung;

    @Setting(key = "produktpass.tck.gegenseite", defaultValue = "TCK_PARTICIPANT",
            description = "Identity of the TCK as this connector sees it (with DCP: the DID of the token it sends)")
    private String gegenseite;

    @Inject
    private SingleParticipantContextSupplier participantContextSupplier;

    @Override
    public String name() {
        return NAME;
    }

    @Override
    public void initialize(ServiceExtensionContext context) {
        if (!Boolean.parseBoolean(vorbereitung)) {
            return;   // no trigger endpoint outside a TCK run
        }
        mappingRegistry.register(new PortMapping(CONTEXT, apiConfiguration.port(), apiConfiguration.path()));
        webService.registerResource(CONTEXT, new TckWebhookController(monitor, negotiationService, transferProcessService,
                participantContextSupplier, gegenseite));
    }

    @Settings
    record TckWebhookApiConfiguration(
            @Setting(key = "web.http." + CONTEXT + ".port", description = "Port for " + CONTEXT + " api context", defaultValue = PORT + "")
            int port,
            @Setting(key = "web.http." + CONTEXT + ".path", description = "Path for " + CONTEXT + " api context", defaultValue = PATH)
            String path
    ) {

    }
}
