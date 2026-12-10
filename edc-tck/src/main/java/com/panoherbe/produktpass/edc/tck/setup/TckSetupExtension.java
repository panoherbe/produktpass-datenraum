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
 *       Panagiotis Herbe - adapted for produktpass-datenraum (2026-12-10): only with produktpass.tck.vorbereitung=true,
 *       participant context of the running connector, real participant DIDs
 *
 */

package com.panoherbe.produktpass.edc.tck.setup;

import org.eclipse.edc.connector.controlplane.asset.spi.index.AssetIndex;
import org.eclipse.edc.connector.controlplane.contract.spi.negotiation.store.ContractNegotiationStore;
import org.eclipse.edc.connector.controlplane.services.spi.contractdefinition.ContractDefinitionService;
import org.eclipse.edc.connector.controlplane.services.spi.policydefinition.PolicyDefinitionService;
import org.eclipse.edc.participantcontext.single.spi.SingleParticipantContextSupplier;
import org.eclipse.edc.runtime.metamodel.annotation.Extension;
import org.eclipse.edc.runtime.metamodel.annotation.Inject;
import org.eclipse.edc.runtime.metamodel.annotation.Setting;
import org.eclipse.edc.spi.monitor.Monitor;
import org.eclipse.edc.spi.system.ServiceExtension;

import static com.panoherbe.produktpass.edc.tck.DataSeed.createAssets;
import static com.panoherbe.produktpass.edc.tck.DataSeed.createContractDefinitions;
import static com.panoherbe.produktpass.edc.tck.DataSeed.createContractNegotiations;
import static com.panoherbe.produktpass.edc.tck.DataSeed.createPolicyDefinitions;
import static com.panoherbe.produktpass.edc.tck.setup.TckSetupExtension.NAME;

/**
 * Loads seed data for the Dataspace Protocol TCK: test datasets, an open policy and contract definition for them, and
 * agreements with fixed ids for the transfer tests. Only with {@code produktpass.tck.vorbereitung=true}
 * ({@code PRODUKTPASS_TCK_VORBEREITUNG=true}); datenraum/start.sh tck switches it on for the TCK run only.
 */
@Extension(NAME)
public class TckSetupExtension implements ServiceExtension {
    public static final String NAME = "DSP TCK Setup";

    @Setting(key = "produktpass.tck.vorbereitung", defaultValue = "false",
            description = "Seed data, guards and trigger endpoints for the Dataspace Protocol TCK")
    private String vorbereitung;

    @Setting(key = "produktpass.tck.gegenseite", defaultValue = "TCK_PARTICIPANT",
            description = "Identity of the TCK as this connector sees it (with DCP: the DID of the token it sends)")
    private String gegenseite;

    @Setting(key = "produktpass.tck.datenadresse", defaultValue = "http://localhost/tck",
            description = "Base URL of the data address of the TCK test datasets")
    private String datenadresse;

    @Setting(key = "edc.participant.id", description = "Id of this participant")
    private String participantId;

    @Inject
    private AssetIndex assetIndex;

    @Inject
    private PolicyDefinitionService policyDefinitionService;

    @Inject
    private ContractDefinitionService contractDefinitionService;

    @Inject
    private ContractNegotiationStore contractNegotiationStore;

    @Inject
    private SingleParticipantContextSupplier participantContextSupplier;

    @Inject
    private Monitor monitor;

    @Override
    public String name() {
        return NAME;
    }

    @Override
    public void prepare() {
        if (!Boolean.parseBoolean(vorbereitung)) {
            return;
        }
        var participantContextId = participantContextSupplier.get().getContent().getParticipantContextId();
        createAssets(participantContextId, datenadresse).forEach(asset -> assetIndex.create(asset));
        createPolicyDefinitions(participantContextId).forEach(definition -> policyDefinitionService.create(definition));
        createContractDefinitions(participantContextId).forEach(definition -> contractDefinitionService.create(definition));
        createContractNegotiations(participantContextId, participantId, gegenseite)
                .forEach(negotiation -> contractNegotiationStore.save(negotiation));
        monitor.withPrefix("TCK").info("Testdaten angelegt (Teilnehmerkontext %s, Gegenseite %s)"
                .formatted(participantContextId, gegenseite));
    }
}
