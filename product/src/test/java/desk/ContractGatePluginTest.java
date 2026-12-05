package desk;

import io.nexum.core.Context;
import io.nexum.core.Plugin;
import io.nexum.core.Scope;
import io.nexum.message.FixMessage;
import io.nexum.message.FixTags;
import io.nexum.transport.Transport;
import io.nexum.transport.TransportEvents;
import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.AtomicBoolean;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

final class ContractGatePluginTest {

    private static final Clock FIXED_Q4_2026 =
            Clock.fixed(Instant.parse("2026-12-05T00:00:00Z"), ZoneOffset.UTC);

    @Test
    void pluginMetadataRegistersTheContractGate() {
        ContractGatePlugin plugin = new ContractGatePlugin(new ContractValidator(FIXED_Q4_2026));

        assertEquals("contract-gate", plugin.name());
        assertEquals(List.of("transport"), plugin.inject());

        List<Plugin> plugins = DeskMain.plugins();
        assertEquals(1, plugins.size());
        assertTrue(plugins.getFirst() instanceof ContractGatePlugin);
    }

    @Test
    void rejectionEnvelopeEchoesOrderIdentityAndStatus() {
        FixMessage order = order("CL-1", "GPU-Z9-TYO-2027Q1", "8000", "2.15");

        FixMessage report = ContractGatePlugin.rejection(order, "unknown GPU model Z9");

        assertEquals("8", report.msgType());
        assertEquals("NONE", report.get(FixTags.ORDER_ID));
        assertEquals("CL-1", report.get(FixTags.CL_ORD_ID));
        assertTrue(report.get(FixTags.EXEC_ID).startsWith("REJ-"));
        assertEquals("8", report.get(FixTags.EXEC_TYPE));
        assertEquals("8", report.get(FixTags.ORD_STATUS));
        assertEquals("99", report.get(FixTags.ORD_REJ_REASON));
        assertEquals("GPU-Z9-TYO-2027Q1", report.get(FixTags.SYMBOL));
        assertEquals("1", report.get(FixTags.SIDE));
        assertEquals("8000", report.get(FixTags.ORDER_QTY));
        assertEquals("0", report.get(FixTags.LEAVES_QTY));
        assertEquals("0", report.get(FixTags.CUM_QTY));
        assertEquals("0", report.get(FixTags.AVG_PX));
        assertEquals("unknown GPU model Z9", report.get(FixTags.TEXT));
    }

    @Test
    void rejectionEnvelopeUsesAlreadySafeValidatorText58() {
        FixMessage order = order("CL-1", "GPU-H100-TYO", "8000", "2.15");
        String safeWhy = "malformed contract code GPU-H100\\u000155\\u003DEVIL"
                + " (expected GPU-<MODEL>-<REGION>-<YYYY>Q<n>, e.g. GPU-H100-TYO-2027Q1)";

        FixMessage report = ContractGatePlugin.rejection(order, safeWhy);

        assertEquals(safeWhy, report.get(FixTags.TEXT));
        assertFalse(report.get(FixTags.TEXT).contains("\u0001"));
        assertFalse(report.get(FixTags.TEXT).contains("55=EVIL"));
    }

    @Test
    void nonNewOrderPassesThroughUntouched() {
        GateHarness harness = GateHarness.start();
        FixMessage cancel = FixMessage.of("F", Map.of(FixTags.SYMBOL, "GPU-Z9-TYO-2027Q1"));
        TransportEvents.InFlight flight = TransportEvents.InFlight.inbound(cancel, "DESK->FUNDX").toClient("FUND_X");
        AtomicBoolean terminalCalled = new AtomicBoolean(false);

        TransportEvents.InFlight result = harness.ctx.waterfall(
                TransportEvents.MESSAGE_INBOUND,
                Scope.client("FUND_X"),
                flight,
                value -> {
                    terminalCalled.set(true);
                    return value;
                });

        assertTrue(terminalCalled.get());
        assertSame(flight, result);
        assertFalse(result.rejected());
        assertTrue(harness.transport.sent.isEmpty());
    }

    @Test
    void nonGpuNewOrderPassesThroughUntouched() {
        GateHarness harness = GateHarness.start();
        FixMessage bp = order("CL-BP", "BP", "1001", "50.00");
        TransportEvents.InFlight flight = TransportEvents.InFlight.inbound(bp, "DESK->FUNDX").toClient("FUND_X");
        AtomicBoolean terminalCalled = new AtomicBoolean(false);

        TransportEvents.InFlight result = harness.ctx.waterfall(
                TransportEvents.MESSAGE_INBOUND,
                Scope.client("FUND_X"),
                flight,
                value -> {
                    terminalCalled.set(true);
                    return value;
                });

        assertTrue(terminalCalled.get());
        assertSame(flight, result);
        assertFalse(result.rejected());
        assertTrue(harness.transport.sent.isEmpty());
    }

    @Test
    void refusedGpuOrderSendsReportAndRejectsTheFlight() {
        GateHarness harness = GateHarness.start();
        FixMessage bad = order("CL-Z9", "GPU-Z9-TYO-2027Q1", "8000", "2.15");
        TransportEvents.InFlight flight = TransportEvents.InFlight.inbound(bad, "DESK->FUNDX").toClient("FUND_X");
        AtomicBoolean terminalCalled = new AtomicBoolean(false);

        TransportEvents.InFlight result = harness.ctx.waterfall(
                TransportEvents.MESSAGE_INBOUND,
                Scope.client("FUND_X"),
                flight,
                value -> {
                    terminalCalled.set(true);
                    return value;
                });

        assertFalse(terminalCalled.get());
        assertTrue(result.rejected());
        assertEquals(
                "unknown GPU model Z9 (contract GPU-Z9-TYO-2027Q1; supported models: H100, H200, B200, B300, MI300X)",
                result.rejectReason());
        assertEquals(1, harness.transport.sent.size());
        Sent sent = harness.transport.sent.getFirst();
        assertEquals("DESK->FUNDX", sent.sessionId());
        assertEquals("8", sent.message().msgType());
        assertEquals("CL-Z9", sent.message().get(FixTags.CL_ORD_ID));
        assertEquals("8", sent.message().get(FixTags.ORD_STATUS));
        assertEquals("8", sent.message().get(FixTags.EXEC_TYPE));
        assertEquals("GPU-Z9-TYO-2027Q1", sent.message().get(FixTags.SYMBOL));
        assertEquals(result.rejectReason(), sent.message().get(FixTags.TEXT));
    }

    private static FixMessage order(String clOrdId, String symbol, String quantity, String price) {
        Map<Integer, String> fields = new LinkedHashMap<>();
        fields.put(FixTags.CL_ORD_ID, clOrdId);
        fields.put(FixTags.SYMBOL, symbol);
        fields.put(FixTags.SIDE, "1");
        fields.put(FixTags.ORDER_QTY, quantity);
        fields.put(FixTags.ORD_TYPE, price == null ? "1" : "2");
        if (price != null) {
            fields.put(FixTags.PRICE, price);
        }
        return FixMessage.of("D", fields);
    }

    private record GateHarness(Context ctx, RecordingTransport transport) {
        static GateHarness start() {
            Context ctx = new Context();
            RecordingTransport transport = new RecordingTransport();
            ctx.register("transport", transport);
            new ContractGatePlugin(new ContractValidator(FIXED_Q4_2026)).apply(ctx);
            return new GateHarness(ctx, transport);
        }
    }

    private record Sent(String sessionId, FixMessage message) {}

    private static final class RecordingTransport implements Transport {
        private final java.util.ArrayList<Sent> sent = new java.util.ArrayList<>();

        @Override
        public boolean send(String sessionId, FixMessage message) {
            sent.add(new Sent(sessionId, message));
            return true;
        }

        @Override
        public Set<String> sessions() {
            return Set.of("DESK->FUNDX");
        }

        @Override
        public boolean isLoggedOn(String sessionId) {
            return true;
        }

        @Override
        public SessionStatus status(String sessionId) {
            return new SessionStatus(sessionId, true, 1, 1, "FIX.4.4");
        }

        @Override
        public boolean logon(String sessionId) {
            return true;
        }

        @Override
        public boolean logout(String sessionId, String reason) {
            return true;
        }

        @Override
        public boolean disconnect(String sessionId, String reason) {
            return true;
        }

        @Override
        public boolean reset(String sessionId) {
            return true;
        }

        @Override
        public boolean resequence(String sessionId, Integer nextSender, Integer nextTarget) {
            return true;
        }
    }
}
