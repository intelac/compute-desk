package desk;

import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

final class ContractValidatorTest {

    private static final String VALID_SYMBOL = "GPU-H100-TYO-2027Q1";
    private static final Clock FIXED_Q4_2026 =
            Clock.fixed(Instant.parse("2026-12-05T00:00:00Z"), ZoneOffset.UTC);

    private final ContractValidator validator = new ContractValidator(FIXED_Q4_2026);

    @Test
    void nonGpuSymbolsPassThroughBeforeQuantityAndPriceRules() {
        accepts("BP", "1001", "50.00");
        accepts("gpu-h100-tyo-2027Q1", "1001", null);
        accepts(null, null, null);
    }

    @Test
    void malformedContractCodeIsRefusedWithTheOffendingSymbol() {
        assertEquals(
                "malformed contract code GPU-H100-TYO (expected GPU-<MODEL>-<REGION>-<YYYY>Q<n>, e.g. GPU-H100-TYO-2027Q1)",
                refuses("GPU-H100-TYO", "8000", "2.15"));
        assertEquals(
                "malformed contract code GPU-H100-TYO-2027Q5 (expected GPU-<MODEL>-<REGION>-<YYYY>Q<n>, e.g. GPU-H100-TYO-2027Q1)",
                refuses("GPU-H100-TYO-2027Q5", "8000", "2.15"));
        assertEquals(
                "malformed contract code GPU-H100-TYO-27Q1 (expected GPU-<MODEL>-<REGION>-<YYYY>Q<n>, e.g. GPU-H100-TYO-2027Q1)",
                refuses("GPU-H100-TYO-27Q1", "8000", "2.15"));
        assertEquals(
                "malformed contract code GPU-Z9-TYO (expected GPU-<MODEL>-<REGION>-<YYYY>Q<n>, e.g. GPU-H100-TYO-2027Q1)",
                refuses("GPU-Z9-TYO", "8000", "2.15"));
    }

    @Test
    void modelsAreAnExactAllowList() {
        accepts("GPU-H100-TYO-2027Q1", "8000", "2.15");
        accepts("GPU-H200-TYO-2027Q1", "8000", "2.15");
        accepts("GPU-B200-TYO-2027Q1", "8000", "2.15");
        accepts("GPU-B300-TYO-2027Q1", "8000", "2.15");
        accepts("GPU-MI300X-TYO-2027Q1", "8000", "2.15");

        assertEquals(
                "unknown GPU model Z9 (contract GPU-Z9-TYO-2027Q1; supported models: H100, H200, B200, B300, MI300X)",
                refuses("GPU-Z9-TYO-2027Q1", "8000", "2.15"));
    }

    @Test
    void regionsAreAnExactAllowList() {
        accepts("GPU-H100-TYO-2027Q1", "8000", "2.15");
        accepts("GPU-H100-SJC-2027Q1", "8000", "2.15");
        accepts("GPU-H100-IAD-2027Q1", "8000", "2.15");
        accepts("GPU-H100-FRA-2027Q1", "8000", "2.15");
        accepts("GPU-H100-SIN-2027Q1", "8000", "2.15");
        accepts("GPU-H100-OSA-2027Q1", "8000", "2.15");

        assertEquals(
                "unknown delivery region XXX (contract GPU-H100-XXX-2027Q1; supported regions: TYO, SJC, IAD, FRA, SIN, OSA)",
                refuses("GPU-H100-XXX-2027Q1", "8000", "2.15"));
    }

    @Test
    void deliveryQuarterMustNotBeBeforeCurrentQuarter() {
        accepts("GPU-H100-TYO-2026Q4", "8000", "2.15");
        accepts("GPU-H100-TYO-2027Q1", "8000", "2.15");

        assertEquals(
                "delivery quarter 2026Q3 is already past (contract GPU-H100-TYO-2026Q3; delivery must not be before the current quarter)",
                refuses("GPU-H100-TYO-2026Q3", "8000", "2.15"));
        assertEquals(
                "delivery quarter 2024Q1 is already past (contract GPU-H100-TYO-2024Q1; delivery must not be before the current quarter)",
                refuses("GPU-H100-TYO-2024Q1", "8000", "2.15"));
    }

    @Test
    void mi300xTradesThrough2027Q2ButNotForPastDelivery() {
        accepts("GPU-MI300X-OSA-2027Q2", "8000", "2.15");
        assertEquals(
                "delivery quarter 2026Q3 is already past (contract GPU-MI300X-OSA-2026Q3; delivery must not be before the current quarter)",
                refuses("GPU-MI300X-OSA-2026Q3", "8000", "2.15"));
    }

    @Test
    void mi300xIsDelistedForAllDeliveryAfter2027Q2() {
        assertEquals("MI300X is delisted after 2027Q2 (contract GPU-MI300X-OSA-2027Q3)",
                refuses("GPU-MI300X-OSA-2027Q3", "8000", "2.15"));
        assertEquals("MI300X is delisted after 2027Q2 (contract GPU-MI300X-FRA-2028Q1)",
                refuses("GPU-MI300X-FRA-2028Q1", "8000", "2.15"));
    }

    @Test
    void otherListedModelsKeepTradingAfterTheCutoffUnderNormalLotRules() {
        accepts("GPU-H100-OSA-2027Q3", "8000", "2.15");
        accepts("GPU-H200-SJC-2028Q1", "8000", "2.15");
        accepts("GPU-B200-FRA-2028Q1", "8000", "2.15");
        accepts("GPU-B300-OSA-2028Q1", "8000", "2.15");
        assertEquals("quantity 9 is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)",
                refuses("GPU-B300-OSA-2028Q1", "9", "2.15"));
    }

    @Test
    void quantityMustBeAMultipleOfEightGpuHours() {
        accepts(VALID_SYMBOL, "8", "2.15");
        accepts(VALID_SYMBOL, "8000", "2.15");
        accepts(VALID_SYMBOL, "0", "2.15");
        accepts(VALID_SYMBOL, "-8", "2.15");

        assertEquals(
                "quantity 1001 is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)",
                refuses(VALID_SYMBOL, "1001.0", "2.15"));
        assertEquals(
                "quantity 1000.5 is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)",
                refuses(VALID_SYMBOL, "1000.5", "2.15"));
        assertEquals(
                "quantity none is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)",
                refuses(VALID_SYMBOL, null, "2.15"));
        assertEquals(
                "quantity lots is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)",
                refuses(VALID_SYMBOL, "lots", "2.15"));
    }

    @Test
    void priceIsRequiredForLimitOnlyRule() {
        assertEquals(
                "market order refused: limit orders only, a limit price is required (Price(44) missing)",
                refuses(VALID_SYMBOL, "8000", null));
    }

    @Test
    void priceBandIsInclusiveAndRendersTwoDecimals() {
        accepts(VALID_SYMBOL, "8000", "0.10");
        accepts(VALID_SYMBOL, "8000", "20.00");
        accepts(VALID_SYMBOL, "8000", "2.15");

        assertEquals(
                "price 0.05 USD per GPU-hour is outside the allowed band 0.10-20.00 USD per GPU-hour",
                refuses(VALID_SYMBOL, "8000", "0.05"));
        assertEquals(
                "price 20.01 USD per GPU-hour is outside the allowed band 0.10-20.00 USD per GPU-hour",
                refuses(VALID_SYMBOL, "8000", "20.01"));
        assertEquals(
                "price 250.00 USD per GPU-hour is outside the allowed band 0.10-20.00 USD per GPU-hour",
                refuses(VALID_SYMBOL, "8000", "250.0"));
        assertEquals(
                "price free USD per GPU-hour is outside the allowed band 0.10-20.00 USD per GPU-hour",
                refuses(VALID_SYMBOL, "8000", "free"));
    }

    @Test
    void malformedSymbolValueInText58IsEscapedAndLengthLimited() {
        String longTail = "X".repeat(200);
        String refusal = refuses("GPU-H100\u000155=EVIL-" + longTail, "8000", "2.15");

        assertTrue(refusal.startsWith("malformed contract code GPU-H100\\u000155\\u003DEVIL-"));
        assertTrue(refusal.contains(Text58Safe.TRUNCATION_MARKER));
        assertFalse(refusal.contains("\u0001"));
        assertFalse(refusal.contains("55=EVIL"));
    }

    @Test
    void unparsableQuantityValueInText58IsEscapedAndLengthLimited() {
        String refusal = refuses(VALID_SYMBOL, "lots\u000138=8000=" + "Q".repeat(200), "2.15");

        assertTrue(refusal.startsWith("quantity lots\\u000138\\u003D8000\\u003D"));
        assertTrue(refusal.contains(Text58Safe.TRUNCATION_MARKER));
        assertFalse(refusal.contains("\u0001"));
        assertFalse(refusal.contains("38=8000"));
    }

    @Test
    void unparsablePriceValueInText58IsEscapedAndLengthLimited() {
        String refusal = refuses(VALID_SYMBOL, "8000", "free\u000144=1.00=" + "P".repeat(200));

        assertTrue(refusal.startsWith("price free\\u000144\\u003D1.00\\u003D"));
        assertTrue(refusal.contains(Text58Safe.TRUNCATION_MARKER));
        assertFalse(refusal.contains("\u0001"));
        assertFalse(refusal.contains("44=1.00"));
    }

    @Test
    void firstRefusingRuleWins() {
        assertEquals(
                "malformed contract code GPU-Z9-TYO (expected GPU-<MODEL>-<REGION>-<YYYY>Q<n>, e.g. GPU-H100-TYO-2027Q1)",
                refuses("GPU-Z9-TYO", "1001", "250.0"));
        assertEquals(
                "unknown GPU model Z9 (contract GPU-Z9-XXX-2024Q1; supported models: H100, H200, B200, B300, MI300X)",
                refuses("GPU-Z9-XXX-2024Q1", "1001", "250.0"));
    }

    @Test
    void totalOverNullsAndGarbage() {
        assertDoesNotThrow(() -> validator.validate("GPU-H100-TYO-2027Q1", null, null));
        assertDoesNotThrow(() -> validator.validate("GPU-H100-TYO-2027Q1", "1E+2000000000", "1E+2000000000"));
        assertDoesNotThrow(() -> validator.validate("GPU-H100-TYO-2027Q1", "not-a-number", "not-a-price"));
        assertDoesNotThrow(() -> validator.validate("GPU-H100-TYO-999999999999999999999Q1", "8", "1.00"));
    }

    private void accepts(String symbol, String quantity, String price) {
        assertTrue(validator.validate(symbol, quantity, price).isEmpty());
    }

    private String refuses(String symbol, String quantity, String price) {
        Optional<String> refusal = validator.validate(symbol, quantity, price);
        assertTrue(refusal.isPresent(), "expected refusal for " + symbol);
        return refusal.orElseThrow();
    }
}
