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
 *       Panagiotis Herbe - adapted for produktpass-datenraum (2026-12-10): guards only with
 *       produktpass.tck.vorbereitung=true; otherwise they never apply and the connector behaves as without them
 *
 */

package com.panoherbe.produktpass.edc.tck.guard;

import org.eclipse.edc.connector.controlplane.contract.spi.event.contractnegotiation.ContractNegotiationEvent;
import org.eclipse.edc.connector.controlplane.contract.spi.negotiation.ContractNegotiationPendingGuard;
import org.eclipse.edc.connector.controlplane.contract.spi.negotiation.store.ContractNegotiationStore;
import org.eclipse.edc.connector.controlplane.transfer.spi.TransferProcessPendingGuard;
import org.eclipse.edc.connector.controlplane.transfer.spi.event.TransferProcessEvent;
import org.eclipse.edc.connector.controlplane.transfer.spi.store.TransferProcessStore;
import org.eclipse.edc.runtime.metamodel.annotation.Inject;
import org.eclipse.edc.runtime.metamodel.annotation.Provider;
import org.eclipse.edc.runtime.metamodel.annotation.Setting;
import org.eclipse.edc.spi.event.EventRouter;
import org.eclipse.edc.spi.monitor.Monitor;
import org.eclipse.edc.spi.system.ServiceExtension;
import org.eclipse.edc.transaction.spi.TransactionContext;

import static com.panoherbe.produktpass.edc.tck.guard.GuardAssembly.createNegotiationRecorder;
import static com.panoherbe.produktpass.edc.tck.guard.GuardAssembly.createNegotiationTriggers;
import static com.panoherbe.produktpass.edc.tck.guard.GuardAssembly.createTransferProcessRecorder;
import static com.panoherbe.produktpass.edc.tck.guard.GuardAssembly.createTransferProcessTriggers;

/**
 * Loads the transition guard. The guards hold every negotiation and transfer in the states the TCK scenarios drive
 * themselves; they are on only for a TCK run ({@code produktpass.tck.vorbereitung=true}).
 */
public class TckGuardExtension implements ServiceExtension {
    private static final String NAME = "DSP TCK Guard";

    @Setting(key = "produktpass.tck.vorbereitung", defaultValue = "false",
            description = "Seed data, guards and trigger endpoints for the Dataspace Protocol TCK")
    private String vorbereitung;

    @Inject
    private ContractNegotiationStore contractNegotiationStore;
    @Inject
    private TransferProcessStore transferProcessStore;
    @Inject
    private TransactionContext transactionContext;
    @Inject
    private EventRouter router;
    @Inject
    private Monitor monitor;

    private ContractNegotiationGuard negotiationGuard;
    private TransferProcessGuard transferProcessGuard;

    @Override
    public String name() {
        return NAME;
    }

    @Provider
    public ContractNegotiationPendingGuard negotiationGuard() {
        if (!Boolean.parseBoolean(vorbereitung)) {
            return negotiation -> false;
        }
        var recorder = createNegotiationRecorder();

        var registry = new StatefulEntityTriggerSubscriber<>(monitor.withPrefix("TckContractNegotiationTrigger"),
                contractNegotiationStore, transactionContext, ContractNegotiationEvent.class,
                ContractNegotiationEvent::getContractNegotiationId);
        createNegotiationTriggers().forEach(registry::register);
        router.register(ContractNegotiationEvent.class, registry);

        negotiationGuard = new ContractNegotiationGuard(cn -> recorder.playNext(cn.getContractOffers().get(0).getAssetId(), cn), contractNegotiationStore);
        return negotiationGuard;
    }

    @Provider
    public TransferProcessPendingGuard transferProcessPendingGuard() {
        if (!Boolean.parseBoolean(vorbereitung)) {
            return process -> false;
        }
        var recorder = createTransferProcessRecorder();

        var registry = new StatefulEntityTriggerSubscriber<>(monitor.withPrefix("TckTransferProcessTrigger"),
                transferProcessStore, transactionContext, TransferProcessEvent.class,
                TransferProcessEvent::getTransferProcessId);
        createTransferProcessTriggers().forEach(registry::register);
        router.register(TransferProcessEvent.class, registry);

        transferProcessGuard = new TransferProcessGuard(tp -> recorder.playNext(tp.getContractId(), tp), transferProcessStore);
        return transferProcessGuard;
    }

    @Override
    public void prepare() {
        if (negotiationGuard != null) {
            negotiationGuard.start();
        }
        if (transferProcessGuard != null) {
            transferProcessGuard.start();
        }
    }

    @Override
    public void shutdown() {
        if (negotiationGuard != null) {
            negotiationGuard.stop();
        }
        if (transferProcessGuard != null) {
            transferProcessGuard.stop();
        }
    }
}
