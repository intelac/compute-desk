package desk;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.Clock;
import java.time.YearMonth;
import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;

/**
 * The desk's GPU-hour forward contract rules — rules 2&#8211;9 of
 * docs/specs/contract-gate.md, evaluated in order, first refusal wins, so the
 * Text(58) a fund receives is deterministic.
 *
 * <p>Pure logic, no engine types: (symbol, quantity, price) in, accept or the
 * exact Text(58) out. {@link ContractGatePlugin} adapts FIX messages to this
 * class and adds rule 1 (35=D only) and rule 10 (the refusal envelope).
 *
 * <p>Total over its inputs: nulls, absent tags and garbage values produce a
 * verdict, never an exception. A gate that throws is swallowed by the engine's
 * dispatch loop and the order would vanish with no report to anyone, so every
 * input outside the rules still fails closed.
 *
 * <p>Quantities and prices are compared as {@link BigDecimal} ({@code compareTo},
 * never string equality), so {@code 1001}, {@code 1001.0} and {@code 1.001E3}
 * behave identically. The Text(58) wording is rendered from the parsed value:
 * quantity with trailing zeros stripped ({@code 1001.0} &rarr; {@code 1001}),
 * price always at two decimals ({@code 250.0} &rarr; {@code 250.00}).
 */
public final class ContractValidator {

    /** Models the desk delivers (rule 4) — exact strings, case-sensitive. */
    static final List<String> MODELS = List.of("H100", "H200", "B200", "B300", "MI300X");

    /** Regions the desk delivers to (rule 5) — exact strings, case-sensitive. */
    static final List<String> REGIONS = List.of("TYO", "SJC", "IAD", "FRA", "SIN", "OSA");

    private static final String MI300X_LAST_DELIVERY = "2027Q2";

    private static final String OUR_PREFIX = "GPU-";
    private static final int FIELD_COUNT = 4; // GPU, MODEL, REGION, YYYYQn
    private static final Pattern QUARTER_FIELD = Pattern.compile("\\d{4}Q[1-4]");
    private static final BigDecimal NODE_HOUR_LOT = BigDecimal.valueOf(8);
    private static final BigDecimal MIN_PRICE = new BigDecimal("0.10");
    private static final BigDecimal MAX_PRICE = new BigDecimal("20.00");

    /**
     * Above this many rendered digits a value prints in compact scientific form
     * instead: 44=1E+2000000000 must not materialise a two-billion-character
     * Text(58). Every value a real counterparty sends is far below this.
     */
    private static final int MAX_RENDERED_DIGITS = 64;

    private final Clock clock;

    /**
     * @param clock the desk's idea of now, injectable so tests pin rule 6 to a
     *     fixed date instead of the day they run
     */
    public ContractValidator(Clock clock) {
        this.clock = clock;
    }

    /** The production validator: the host clock decides the current quarter. */
    public static ContractValidator withSystemClock() {
        return new ContractValidator(Clock.systemDefaultZone());
    }

    /**
     * Rules 2&#8211;9 in order; the first refusing rule wins.
     *
     * @param symbol   Symbol(55) as it arrived, or null when the tag is absent
     * @param quantity OrderQty(38) as it arrived, or null
     * @param price    Price(44) as it arrived, or null for a market order
     * @return empty to accept the order — including the rule-2 pass-through of
     *     anything that is not a GPU- contract — or the exact Text(58) refusal
     */
    public Optional<String> validate(String symbol, String quantity, String price) {
        // Rule 2 — symbols that are not GPU contracts are not ours; pass through
        // whatever their quantity and price. Case-sensitive: gpu-... is not ours.
        if (symbol == null || !symbol.startsWith(OUR_PREFIX)) {
            return Optional.empty();
        }
        // Rule 3 — contract code shape, before membership: an unknown model is a
        // membership failure (rule 4), never reported as a malformed code.
        String[] fields = symbol.split("-", -1);
        if (fields.length != FIELD_COUNT || !QUARTER_FIELD.matcher(fields[FIELD_COUNT - 1]).matches()) {
            return Optional.of("malformed contract code " + Text58Safe.value(symbol)
                    + " (expected GPU-<MODEL>-<REGION>-<YYYY>Q<n>, e.g. GPU-H100-TYO-2027Q1)");
        }
        String model = fields[1];
        String region = fields[2];
        String quarter = fields[3];
        String safeSymbol = Text58Safe.value(symbol);

        // Rule 4 — listed models, exact and case-sensitive.
        if (!MODELS.contains(model)) {
            return Optional.of("unknown GPU model " + Text58Safe.value(model) + " (contract " + safeSymbol
                    + "; supported models: " + String.join(", ", MODELS) + ")");
        }
        // Rule 5 — listed delivery regions, exact and case-sensitive.
        if (!REGIONS.contains(region)) {
            return Optional.of("unknown delivery region " + Text58Safe.value(region) + " (contract " + safeSymbol
                    + "; supported regions: " + String.join(", ", REGIONS) + ")");
        }
        // Rule 6 — fixed-width YYYYQn from rule 3 sorts in calendar order.
        if ("MI300X".equals(model) && quarter.compareTo(MI300X_LAST_DELIVERY) > 0) {
            return Optional.of("MI300X is delisted after " + MI300X_LAST_DELIVERY + " (contract " + safeSymbol + ")");
        }
        if (isPast(quarter)) {
            return Optional.of("delivery quarter " + quarter + " is already past (contract " + safeSymbol
                    + "; delivery must not be before the current quarter)");
        }
        // Rule 7 — whole 8-GPU node-hours.
        Optional<String> lot = lotRefusal(quantity);
        if (lot.isPresent()) {
            return lot;
        }
        // Rule 8 — limit orders only; Price(44) absent means market.
        if (price == null) {
            return Optional.of("market order refused: limit orders only, "
                    + "a limit price is required (Price(44) missing)");
        }
        // Rule 9 — the price band, inclusive at both ends.
        return bandRefusal(price);
    }

    /** Rule 6: quarter index arithmetic, the current quarter itself allowed. */
    private boolean isPast(String quarterField) {
        YearMonth now = YearMonth.now(clock);
        long current = quarterIndex(now.getYear(), (now.getMonthValue() - 1) / 3 + 1);
        long delivery = quarterIndex(
                Integer.parseInt(quarterField.substring(0, 4)),
                quarterField.charAt(5) - '0');
        return delivery < current;
    }

    private static long quarterIndex(int year, int quarter) {
        return (long) year * 4 + (quarter - 1);
    }

    /**
     * Rule 7. Absent and unparsable quantities fail closed here rather than
     * passing through (a bypass of the lot rule) or throwing (a silent drop).
     * 0 is a multiple of 8 and passes as written — the spec leaves 0 and
     * negative quantities out of scope, pinned by a unit test.
     */
    private static Optional<String> lotRefusal(String raw) {
        if (raw == null) {
            return Optional.of(lotText(Text58Safe.value(null)));
        }
        BigDecimal quantity;
        try {
            quantity = new BigDecimal(raw);
        } catch (NumberFormatException garbage) {
            return Optional.of(lotText(Text58Safe.value(raw)));
        }
        BigDecimal renderedQuantity = quantity.stripTrailingZeros();
        if (!renderable(renderedQuantity)) {
            return Optional.of(lotText(Text58Safe.value(quantity.toString())));
        }
        if (quantity.remainder(NODE_HOUR_LOT).signum() != 0) {
            return Optional.of(lotText(Text58Safe.value(renderQuantity(quantity))));
        }
        return Optional.empty();
    }

    private static String lotText(String rendered) {
        return "quantity " + rendered + " is not a whole 8-GPU node-hour lot"
                + " (quantity must be a multiple of 8 GPU-hours)";
    }

    /**
     * Rule 9. Unparsable prices fail closed under this rule, the raw value named.
     */
    private static Optional<String> bandRefusal(String raw) {
        BigDecimal price;
        try {
            price = new BigDecimal(raw);
        } catch (NumberFormatException garbage) {
            return Optional.of(bandText(Text58Safe.value(raw)));
        }
        if (price.compareTo(MIN_PRICE) < 0 || price.compareTo(MAX_PRICE) > 0) {
            return Optional.of(bandText(Text58Safe.value(renderPrice(price))));
        }
        return Optional.empty();
    }

    private static String bandText(String rendered) {
        return "price " + rendered + " USD per GPU-hour"
                + " is outside the allowed band 0.10-20.00 USD per GPU-hour";
    }

    /** {quantity}: parsed value, trailing zeros stripped — 1001.0 renders 1001. */
    private static String renderQuantity(BigDecimal quantity) {
        BigDecimal stripped = quantity.stripTrailingZeros();
        return plainOrCompact(stripped);
    }

    /** {price}: always two decimals — 250.0 renders 250.00. */
    private static String renderPrice(BigDecimal price) {
        if (!renderable(price)) {
            return price.toString();
        }
        return price.setScale(2, RoundingMode.HALF_UP).toPlainString();
    }

    private static String plainOrCompact(BigDecimal value) {
        return renderable(value) ? value.toPlainString() : value.toString();
    }

    /**
     * Guard against a hostile exponent: toPlainString of 1E+2000000000 would
     * expand to two billion characters. Compact scientific form stays short and
     * is what the value already looked like on the wire. Parsing is safe — the
     * raw string is bounded by the FIX message length.
     */
    private static boolean renderable(BigDecimal value) {
        return (long) value.precision() + Math.abs((long) value.scale()) <= MAX_RENDERED_DIGITS;
    }
}
