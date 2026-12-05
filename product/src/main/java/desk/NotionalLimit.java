package desk;

import java.math.BigDecimal;
import java.text.NumberFormat;
import java.util.Locale;
import java.util.Optional;

/** Per-order USD limit, evaluated only after the GPU contract gate accepts. */
final class NotionalLimit {
    private static final BigDecimal LIMIT = new BigDecimal("250000");

    private NotionalLimit() {}

    /** Both fields are the original FIX decimals, already validated by the contract gate. */
    static Optional<String> refusal(String quantity, String price) {
        BigDecimal hours = new BigDecimal(quantity).stripTrailingZeros();
        BigDecimal actual = hours.multiply(new BigDecimal(price));
        if (actual.compareTo(LIMIT) <= 0) {
            return Optional.empty();
        }
        return Optional.of("order notional " + usd(actual) + " USD exceeds per-order limit of "
                + usd(LIMIT) + " USD");
    }

    private static String usd(BigDecimal value) {
        BigDecimal exact = value.stripTrailingZeros();
        NumberFormat grouped = NumberFormat.getNumberInstance(Locale.US);
        grouped.setMaximumFractionDigits(Math.max(0, exact.scale()));
        return grouped.format(exact);
    }
}
