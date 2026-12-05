# Issue 6 — FIX message stream on the trading desk

Clarified request: “a FIX message stream view on the 8282 page, newest first, one row per message in or out (time, direction, side of the desk, MsgType, ClOrdID, symbol, key fields); clicking a row shows every tag=value of that message, like the NEXUM monitor at 8181 does. No per-rule check results. Done when qa/desk_ui_demo.mjs also opens one 35=D and one 35=8 message and asserts its tags show.”

Use the role headings `Client (simulated fund FUNDX)` above the order ticket and `Broker desk view` above both the blotter and FIX stream. The fund sends orders; the broker desk checks and forwards to market; reports come back. Label client/market and IN/OUT from the desk's perspective.

Show only observed local probe messages, including real repeats, not duplicate rows from polling. Preserve the selected wire occurrence while retained and display its fields in original order, including repeated tags, with visible SOH separators. Do not invent missing fields or evicted traffic. Preserve loopback restrictions, existing sections, trading behaviour and the five-ticket headed demo including its final hold. No order-level expansion, derived order history or per-rule results.
