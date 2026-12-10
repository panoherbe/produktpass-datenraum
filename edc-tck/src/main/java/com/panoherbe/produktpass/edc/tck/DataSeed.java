/*
 *  Copyright (c) 2026 Metaform Systems, Inc.
 *
 *  This program and the accompanying materials are made available under the
 *  terms of the Apache License, Version 2.0 which is available at
 *  https://www.apache.org/licenses/LICENSE-2.0
 *
 *  SPDX-License-Identifier: Apache-2.0
 *
 *  Contributors:
 *       Metaform Systems, Inc. - initial API and implementation
 *       Panagiotis Herbe - adapted for produktpass-datenraum (2026-12-10): real counterparty DIDs instead of fixed
 *       test identities, data address of the test datasets, assets only in the TCK contract definition
 *
 */

package com.panoherbe.produktpass.edc.tck;

import org.eclipse.edc.connector.controlplane.asset.spi.domain.Asset;
import org.eclipse.edc.connector.controlplane.contract.spi.types.agreement.ContractAgreement;
import org.eclipse.edc.connector.controlplane.contract.spi.types.negotiation.ContractNegotiation;
import org.eclipse.edc.connector.controlplane.contract.spi.types.negotiation.ContractNegotiationStates;
import org.eclipse.edc.connector.controlplane.contract.spi.types.offer.ContractDefinition;
import org.eclipse.edc.connector.controlplane.policy.spi.PolicyDefinition;
import org.eclipse.edc.policy.model.Action;
import org.eclipse.edc.policy.model.Permission;
import org.eclipse.edc.policy.model.Policy;
import org.eclipse.edc.policy.model.PolicyType;
import org.eclipse.edc.spi.query.Criterion;
import org.eclipse.edc.spi.types.domain.DataAddress;

import java.util.List;
import java.util.Set;

import static java.util.stream.Collectors.toSet;

/**
 * Seed data for the TCK scenarios.
 */
public class DataSeed {
    private static final Set<String> ASSET_IDS = Set.of("ACN0101", "ACN0102", "ACN0103", "ACN0104",
            "ACN0201", "ACN0202", "ACN0203", "ACN0204", "ACN0205", "ACN0206", "ACN0207",
            "ACN0301", "ACN0302", "ACN0303", "ACN0304",
            "CAT0101", "CAT0102");
    private static final Set<String> AGREEMENT_IDS = Set.of(
            "ATP0101", "ATP0102", "ATP0103", "ATP0104", "ATP0105",
            "ATP0201", "ATP0202", "ATP0203", "ATP0204", "ATP0205",
            "ATP0301", "ATP0302", "ATP0303", "ATP0304", "ATP0305", "ATP0306",
            "ATPC0101", "ATPC0102", "ATPC0103", "ATPC0104", "ATPC0105",
            "ATPC0201", "ATPC0202", "ATPC0203", "ATPC0204", "ATPC0205",
            "ATPC0301", "ATPC0302", "ATPC0303", "ATPC0304", "ATPC0305", "ATPC0306");
    private static final String POLICY_ID = "P123";
    private static final String CONTRACT_DEFINITION_ID = "CD123";
    private static final String PROTOCOL = "dataspace-protocol-http:2025-1";

    private DataSeed() {
    }

    /**
     * Test datasets of the TCK. Changed: they carry a data address with a base URL (the connector under test has a real
     * data plane) and pruefstatus = freigegeben (the provider only offers approved datasets).
     */
    public static Set<Asset> createAssets(String participantContextId, String baseUrl) {
        var assets = ASSET_IDS.stream().map(id -> createAsset(id, participantContextId, baseUrl)).collect(toSet());
        assets.add(createAsset("ATP0101", participantContextId, baseUrl));
        return assets;
    }

    public static Set<PolicyDefinition> createPolicyDefinitions(String participantContextId) {
        var permission = Permission.Builder.newInstance()
                .action(Action.Builder.newInstance().type("http://www.w3.org/ns/odrl/2/use").build())
                .build();
        return Set.of(PolicyDefinition.Builder.newInstance()
                .id(POLICY_ID)
                .policy(Policy.Builder.newInstance().permission(permission).build())
                .participantContextId(participantContextId)
                .build());
    }

    /**
     * Changed: the open TCK contract definition selects only the TCK datasets, never the real offers of the provider.
     */
    public static Set<ContractDefinition> createContractDefinitions(String participantContextId) {
        return Set.of(ContractDefinition.Builder.newInstance()
                .id(CONTRACT_DEFINITION_ID)
                .accessPolicyId(POLICY_ID)
                .contractPolicyId(POLICY_ID)
                .assetsSelector(List.of(Criterion.criterion("https://w3id.org/edc/v0.0.1/ns/id", "in",
                        List.copyOf(ASSET_IDS))))
                .participantContextId(participantContextId)
                .build());
    }

    /**
     * Changed: agreements name the real participants. With DCP the connector knows the TCK only by the DID of the
     * token it sends (counterparty); ATP* are agreements in which this connector is the provider, ATPC* those in
     * which it is the consumer.
     */
    public static Set<ContractNegotiation> createContractNegotiations(String participantContextId, String self,
                                                                      String counterparty) {
        return AGREEMENT_IDS.stream()
                .map(id -> createContractNegotiation(id, participantContextId, self, counterparty))
                .collect(toSet());
    }

    private static Asset createAsset(String id, String participantContextId, String baseUrl) {
        return Asset.Builder.newInstance()
                .id(id)
                .property("name", "TCK-Datensatz " + id)
                .property("pruefstatus", "freigegeben")
                .dataAddress(DataAddress.Builder.newInstance().type("HttpData").property("baseUrl", baseUrl).build())
                .participantContextId(participantContextId)
                .build();
    }

    private static ContractNegotiation createContractNegotiation(String id, String participantContextId, String self,
                                                                 String counterparty) {
        var consumerSide = id.startsWith("ATPC");
        return ContractNegotiation.Builder.newInstance()
                .contractAgreement(ContractAgreement.Builder.newInstance()
                        .id(id)
                        .providerId(consumerSide ? counterparty : self)
                        .consumerId(consumerSide ? self : counterparty)
                        .assetId("ATP0101")
                        .contractSigningDate(System.currentTimeMillis())
                        // Changed: the agreement policy names provider, consumer and target; a real data plane
                        // needs them to start the transfer (EDC's own TCK runtime replaces the data plane by a no-op)
                        .policy(Policy.Builder.newInstance()
                                .type(PolicyType.CONTRACT)
                                .assigner(consumerSide ? counterparty : self)
                                .assignee(consumerSide ? self : counterparty)
                                .target("ATP0101")
                                .build())
                        .participantContextId(participantContextId)
                        .agreementId(id)
                        .build())
                .type(consumerSide ? ContractNegotiation.Type.CONSUMER : ContractNegotiation.Type.PROVIDER)
                .state(ContractNegotiationStates.FINALIZED.code())
                .counterPartyId(counterparty)
                .counterPartyAddress("http://tck:8083")
                .protocol(PROTOCOL)
                .participantContextId(participantContextId)
                .build();
    }
}
