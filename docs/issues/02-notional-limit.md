# Refuse GPU orders over the per-order notional limit

Notional = quantity (GPU-hours) x price (USD per GPU-hour). A single order over
250,000 USD is refused, with a Text(58) that says the notional and the
250,000 limit. At or under the limit it goes to the venue.

Done when `python3 qa/desk_conformance.py risk` passes and `contract` still does.
