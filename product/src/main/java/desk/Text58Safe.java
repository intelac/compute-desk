package desk;

/**
 * Renders client-controlled values so they are safe to concatenate into
 * ExecutionReport Text(58): no FIX delimiters or control characters, no raw
 * equals sign that can look like a tag separator, and a fixed length cap.
 */
final class Text58Safe {

    static final int MAX_VALUE_CHARS = 80;
    static final String TRUNCATION_MARKER = "...[truncated]";

    private Text58Safe() {
    }

    /**
     * Replace SOH and every other ISO control character with an ASCII escape,
     * replace '=' with its escape so it cannot resemble tag=value syntax, and
     * cap the rendered value with an explicit truncation marker.
     */
    static String value(String raw) {
        if (raw == null) {
            return "none";
        }
        StringBuilder out = new StringBuilder(Math.min(raw.length(), MAX_VALUE_CHARS));
        for (int i = 0; i < raw.length(); i++) {
            char ch = raw.charAt(i);
            if (ch == '=') {
                out.append("\\u003D");
            } else if (Character.isISOControl(ch)) {
                appendUnicodeEscape(out, ch);
            } else {
                out.append(ch);
            }
            if (out.length() > MAX_VALUE_CHARS) {
                break;
            }
        }
        return truncate(out.toString());
    }

    private static void appendUnicodeEscape(StringBuilder out, char ch) {
        out.append("\\u");
        String hex = Integer.toHexString(ch).toUpperCase();
        for (int pads = hex.length(); pads < 4; pads++) {
            out.append('0');
        }
        out.append(hex);
    }

    private static String truncate(String value) {
        if (value.length() <= MAX_VALUE_CHARS) {
            return value;
        }
        int keep = MAX_VALUE_CHARS - TRUNCATION_MARKER.length();
        return value.substring(0, keep) + TRUNCATION_MARKER;
    }
}
