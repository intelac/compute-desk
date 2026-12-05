package desk;

import io.nexum.core.Context;
import io.nexum.core.Events;
import io.nexum.core.Plugin;
import io.nexum.core.Scope;
import io.nexum.message.FixMessage;
import io.nexum.message.FixTags;
import io.nexum.routing.OutboundPath;
import io.nexum.transport.Transport;
import io.nexum.transport.TransportEvents;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

/**
 * The contract gate — rule 1 and rule 10 of docs/specs/contract-gate.md, the
 * only engine-facing part of the feature.
 *
 * <p>Mounted on the fund client's layer of the inbound waterfall, it examines
 * NewOrderSingle (35=D) only and hands the order's fields to the pure
 * {@link ContractValidator}. Accepted orders go through untouched
 * ({@code next.apply(flight)}, never rewritten); a refused order is held back
 * with {@code flight.reject(...)} — nothing downstream runs, so nothing is
 * minted, journalled or sent to the venue — and the fund receives the rule-10
 * ExecutionReport rejection, sent here because the engine sends nothing on its
 * own.
 *
 * <p>Deliberately thin: it only translates between FIX and the validator.
 */
public final class ContractGatePlugin implements Plugin {

    /** The fund client in config/desk.yaml (fingerprint 115=FUNDX). */
    static final String CLIENT = "FUND_X";

    private final ContractValidator validator;

    /** Production constructor: the host clock decides the current quarter. */
    public ContractGatePlugin() {
        this(ContractValidator.withSystemClock());
    }

    /** @param validator injected so tests can pin the current quarter */
    ContractGatePlugin(ContractValidator validator) {
        this.validator = validator;
    }

    @Override
    public String name() {
        return "contract-gate";
    }

    @Override
    public List<String> inject() {
        return List.of("transport"); // makes the transport load first
    }

    @Override
    public void apply(Context ctx) {
        Transport transport = ctx.get("transport");
        ctx.onGate(TransportEvents.MESSAGE_INBOUND, Scope.client(CLIENT),
                (Events.Gate<TransportEvents.InFlight>) (flight, next) ->
                        gate(flight, next, ctx, transport));
    }

    private TransportEvents.InFlight gate(
            TransportEvents.InFlight flight,
            Events.Next<TransportEvents.InFlight> next,
            Context ctx,
            Transport transport) {

        FixMessage order = flight.message();
        // Rule 1 — only NewOrderSingle is examined; everything else passes.
        if (!"D".equals(order.msgType())) {
            return next.apply(flight);
        }
        Optional<String> refusal = validator.validate(
                order.get(FixTags.SYMBOL),
                order.get(FixTags.ORDER_QTY),
                order.get(FixTags.PRICE));
        if (refusal.isEmpty()) {
            return next.apply(flight); // accepted, never rewritten
        }
        // Rule 10 — tell the fund, then hold the order back. The report leaves
        // on the outbound waterfall, which this inbound gate never sees.
        OutboundPath.toClient(ctx, transport, flight.clientId(), flight.sessionId(),
                rejection(order, refusal.get()));
        return flight.reject(refusal.get());
    }

    /**
     * The rule-10 envelope, verbatim from the verified example in
     * docs/nexum-cheatsheet.md: 35=8, 37=NONE, 11 echoed unchanged, 17=REJ-,
     * 150=8, 39=8, 103=99 (Other), 55, 54, 38, 151=0, 14=0, 6=0, 58=why.
     */
    static FixMessage rejection(FixMessage order, String why) {
        Map<Integer, String> f = new LinkedHashMap<>();
        f.put(FixTags.ORDER_ID, "NONE");
        putIfPresent(f, FixTags.CL_ORD_ID, order.get(FixTags.CL_ORD_ID));
        f.put(FixTags.EXEC_ID, "REJ-" + UUID.randomUUID());
        f.put(FixTags.EXEC_TYPE, "8");
        f.put(FixTags.ORD_STATUS, "8");
        f.put(FixTags.ORD_REJ_REASON, "99"); // Other
        putIfPresent(f, FixTags.SYMBOL, order.get(FixTags.SYMBOL));
        putIfPresent(f, FixTags.SIDE, order.get(FixTags.SIDE));
        putIfPresent(f, FixTags.ORDER_QTY, order.get(FixTags.ORDER_QTY));
        f.put(FixTags.LEAVES_QTY, "0");
        f.put(FixTags.CUM_QTY, "0");
        f.put(FixTags.AVG_PX, "0");
        f.put(FixTags.TEXT, why);
        return FixMessage.of("8", f);
    }

    /**
     * An absent tag stays absent: FixMessage.of copies its map, and copying a
     * null value would throw — the gate must never throw.
     */
    private static void putIfPresent(Map<Integer, String> fields, int tag, String value) {
        if (value != null) {
            fields.put(tag, value);
        }
    }
}
