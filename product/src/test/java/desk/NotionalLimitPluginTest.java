package desk;

import io.nexum.core.Context;
import io.nexum.core.Scope;
import io.nexum.message.FixMessage;
import io.nexum.message.FixTags;
import io.nexum.transport.TransportEvents;
import io.nexum.transport.TransportEvents.InFlight;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;

import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.jupiter.api.Assertions.*;

/** Exercise the production gate sequence, with an in-memory fund and routing continuation. */
final class NotionalLimitPluginTest {
    private static final String FUND = "FUND_X";
    private static final String SESSION = "origin-session";
    // A listed, non-expiring model in the last representable delivery quarter.
    private static final String GPU = "GPU-H100-TYO-9999Q4";

    private final Context ctx = new Context();
    private final RecordingTransport transport = new RecordingTransport();

    @BeforeEach
    void mountDeskGates() {
        ctx.register("transport", transport);
        DeskMain.plugins().forEach(plugin -> plugin.apply(ctx));
    }

    @ParameterizedTest
    @ValueSource(strings = {"1", "2"})
    void overLimitOrderOnEitherSideStopsBeforeRoutingAndNotifiesFund(String side) {
        FixMessage order = message("D", GPU, "160000", "2.15", side);
        FixMessage report = assertRefused(order,
                "order notional 344,000 USD exceeds per-order limit of 250,000 USD");
        assertEquals("NONE", report.get(FixTags.ORDER_ID));
        assertTrue(report.get(FixTags.EXEC_ID).startsWith("REJ-"));
        assertEquals("99", report.get(FixTags.ORD_REJ_REASON));
        assertEquals(side, report.get(FixTags.SIDE));
        assertEquals("160000", report.get(FixTags.ORDER_QTY));
        assertEquals("0", report.get(FixTags.LEAVES_QTY));
        assertEquals("0", report.get(FixTags.CUM_QTY));
        assertEquals("0", report.get(FixTags.AVG_PX));
    }

    @Test
    void validOrdersAtAndBelowLimitPassIndependently() {
        assertPasses(FUND, message("D", GPU, "116000", "2.15", "1"));
        assertPasses(FUND, message("D", GPU, "125000", "2.00", "2"));
    }

    @ParameterizedTest
    @CsvSource({
            "8000,250,price 250.00 USD per GPU-hour is outside the allowed band 0.10-20.00 USD per GPU-hour",
            "160001,2.15,quantity 160001 is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)",
            ",2.15,quantity none is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)",
            "oops,2.15,quantity oops is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)",
            "160000,,'market order refused: limit orders only, a limit price is required (Price(44) missing)'",
            "160000,free=1,price free\\u003D1 USD per GPU-hour is outside the allowed band 0.10-20.00 USD per GPU-hour"
    })
    void contractRefusalWinsUnchanged(String quantity, String price, String contractReason) {
        assertRefused(message("D", GPU, quantity, price, "1"), contractReason);
    }

    @Test
    void outOfScopeFlightsPassUntouchedEvenWithAnExcessOrMissingFields() {
        assertPasses(FUND, message("F", GPU, "160000", "2.15", "2"));
        assertPasses(FUND, message("D", "BP", "160000", "2.15", "1"));
        assertPasses(FUND, message("D", "gpu-H100-TYO-9999Q4", "160000", "2.15", "1"));
        assertPasses(FUND, message("D", null, null, null, "1"));
        assertPasses("OTHER_CLIENT", message("D", GPU, "160000", "2.15", "1"));
    }

    private void assertPasses(String client, FixMessage order) {
        InFlight flight = InFlight.inbound(order, SESSION).toClient(client);
        AtomicInteger forwarded = new AtomicInteger();
        InFlight result = ctx.waterfall(TransportEvents.MESSAGE_INBOUND, Scope.client(client), flight, next -> {
            forwarded.incrementAndGet();
            assertSame(flight, next);
            return next;
        });
        assertEquals(1, forwarded.get());
        assertSame(flight, result);
        assertFalse(result.rejected());
        assertTrue(transport.sent.isEmpty());
    }

    private FixMessage assertRefused(FixMessage order, String reason) {
        InFlight flight = InFlight.inbound(order, SESSION).toClient(FUND);
        InFlight result = ctx.waterfall(TransportEvents.MESSAGE_INBOUND, Scope.client(FUND), flight,
                next -> fail("refused order continued to routing"));
        assertTrue(result.rejected());
        assertEquals(reason, result.rejectReason());
        assertEquals(1, transport.sent.size());
        RecordingTransport.Sent sent = transport.sent.getFirst();
        assertEquals(SESSION, sent.sessionId());
        FixMessage report = sent.message();
        assertEquals("8", report.msgType());
        assertEquals("8", report.get(FixTags.EXEC_TYPE));
        assertEquals("8", report.get(FixTags.ORD_STATUS));
        assertEquals(order.get(FixTags.CL_ORD_ID), report.get(FixTags.CL_ORD_ID));
        assertEquals(order.get(FixTags.SYMBOL), report.get(FixTags.SYMBOL));
        assertEquals(reason, report.get(FixTags.TEXT));
        return report;
    }

    private static FixMessage message(String type, String symbol, String quantity, String price, String side) {
        Map<Integer, String> fields = new HashMap<>();
        fields.put(FixTags.CL_ORD_ID, "fund-42");
        fields.put(FixTags.SIDE, side);
        fields.put(FixTags.ORD_TYPE, price == null ? "1" : "2");
        if (symbol != null) fields.put(FixTags.SYMBOL, symbol);
        if (quantity != null) fields.put(FixTags.ORDER_QTY, quantity);
        if (price != null) fields.put(FixTags.PRICE, price);
        return FixMessage.of(type, fields);
    }
}
