package desk;

import org.junit.jupiter.api.Test;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;

final class NotionalLimitTest {
    @Test
    void acceptsUpToAndIncludingTheLimitWithoutRounding() {
        assertEquals(Optional.empty(), NotionalLimit.refusal("116000", "2.15"));
        assertEquals(Optional.empty(), NotionalLimit.refusal("125000.00", "2.00"));
        assertEquals(Optional.empty(), NotionalLimit.refusal("125000", "1.99999999999999999999"));
    }

    @Test
    void reportsExactGroupedAmountsWithoutPadding() {
        assertEquals("order notional 344,000 USD exceeds per-order limit of 250,000 USD",
                NotionalLimit.refusal("1.60000E5", "2.150").orElseThrow());
        assertEquals("order notional 250,000.00125 USD exceeds per-order limit of 250,000 USD",
                NotionalLimit.refusal("125000", "2.00000001").orElseThrow());
    }

    @Test
    void rejectsAnExcessTooSmallForBinaryFloatingPoint() {
        assertEquals("order notional 250,000.00000000000000125 USD exceeds per-order limit of 250,000 USD",
                NotionalLimit.refusal("125000", "2.00000000000000000001").orElseThrow());
    }
}
