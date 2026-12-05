# Per-order notional limit

## Goal

Refuse a fund's GPU order before routing if its notional exceeds 250,000 USD, tell the fund both amounts, and forward contract-valid orders at or below the limit ([issue #2](../issues/02-notional-limit.md)).

## Rules

1. Apply the limit only to inbound NewOrderSingle (35=D) from `FUND_X` whose Symbol(55) starts with `GPU-` (case-sensitive). Check each order independently, on either side. Other message types and absent or non-GPU symbols pass through this check unchanged, regardless of quantity or price.
2. Apply the [contract gate](contract-gate.md) first. If it refuses, its first failing rule supplies the fund's exact Text(58), unchanged; do not calculate notional or issue a second rejection. For example, 8,000 GPU-hours at 250 USD/GPU-hour fails the price band, not the notional limit. Missing or unparsable OrderQty(38) or Price(44) stays a contract refusal, never an assumed zero.
3. For a contract-valid GPU order, multiply OrderQty(38), in GPU-hours, by Price(44), in USD per GPU-hour. Use the exact base-10 values from the FIX fields and compare the exact product numerically with `250000`. Do not convert through binary floating point, round either input or the product to cents, or compare formatted strings. If the product is **less than or equal to** the limit, forward through normal routing without modifying the order at the gate. For example, `125000 × 2.00 = 250000` passes; `125000 × 2.00000001 = 250000.00125` does not.
4. If the product is **strictly greater than** the limit, stop routing: no venue NewOrderSingle for that order, now or later. Send the originating fund exactly one rejection using the existing ExecutionReport envelope: `35=8`, `150=8`, `39=8`, original ClOrdID(11) and Symbol(55). Exact Text(58): `order notional {actual} USD exceeds per-order limit of 250,000 USD`. Render `{actual}` as the exact product with comma thousands separators, a decimal point if needed, and no insignificant fractional zeros. Thus the fractional excess in rule 3 reads `250,000.00125`, not `250,000`.

## Acceptance

The following commands are acceptance criteria for QA, not steps for the spec stage. Each must exit 0 with no skipped checks.

| Command | Required result |
|---|---|
| `python3 qa/desk_conformance.py risk` | 2/2 passed |
| `python3 qa/desk_conformance.py contract` | 10/10 passed |
| `python3 qa/desk_conformance.py` | 12/12 passed in one run |

Both `[risk]` checks use `GPU-H100-TYO-<next quarter>`:

| Check name | Required outcome |
|---|---|
| an order over 250,000 USD notional is refused | 160,000 × 2.15 = 344,000 USD. No venue order; the fund's Text(58) is `order notional 344,000 USD exceeds per-order limit of 250,000 USD`. |
| an order just under the limit reaches the venue | 116,000 × 2.15 = 249,400 USD. The venue receives the order. |

The probe checks for `250,000` in the rejection text; that substring alone does not establish the actual amount or absence of a venue copy. Verify both legs on refusal and cover the equality and fractional-excess examples in rule 3 independently of the two probe fixtures.

All ten `[contract]` checks retain their existing outcomes and reasons:

| Check name | Expected outcome |
|---|---|
| a well-formed H100 Tokyo forward reaches the venue | Forward |
| every listed model and region is accepted | Forward the listed MI300X/FRA fixture |
| an unknown GPU model is refused, and the fund is told which | Reject; text contains `Z9` |
| an unknown delivery region is refused | Reject; text contains `XXX` |
| a delivery quarter already past is refused | Reject; text contains `2024Q1` |
| a malformed contract code is refused | Reject; text contains `GPU-H100-TYO` |
| quantity must be whole 8-GPU node-hours | Reject; text contains `8` |
| a price outside 0.10-20.00 USD per GPU-hour is refused | Reject; text contains `250` |
| a market order (no price) is refused | Reject; text contains `price` |
| symbols that are not GPU contracts pass untouched | Forward `BP` unchanged at the gate |

## Design

Add `desk.NotionalLimitPlugin` to `DeskMain.plugins()` after `desk.ContractGatePlugin`; the contract gate must run first. Mount the new gate on `TransportEvents.MESSAGE_INBOUND` at `Scope.client("FUND_X")`, before routing. Keep the exact decimal calculation, comparison and reason in a pure `desk.NotionalLimit` class so boundary cases need no FIX session.

On pass, continue with the original flight. On refusal, reuse `ContractGatePlugin.rejection(order, why)` and send the report via `OutboundPath.toClient` using the originating client and session. Return `flight.reject(why)` without invoking the next gate. Holding the order back does not itself notify the fund.

## Out of scope

No accumulated exposure across orders, positions or fills; no currency conversion, configurable limits, cancel/replace checks or new quantity, price or listing rules. Venue execution, normal routing identifiers, the NEXUM engine and the human-written conformance checks are unchanged.
