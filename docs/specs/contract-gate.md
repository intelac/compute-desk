# contract-gate

Feature: `docs/issues/01-contract-gate.md` (issue #1) — validate GPU-hour forward
contracts before they reach the venue. Definition of done:
`python3 qa/desk_conformance.py contract` passes.

## Changes

- 2026-12-05 — [Issue #3](../issues/03-maintenance-b300-osa.md) lists B300 and
  Osaka (OSA). MI300X's last listed delivery is 2027Q2 inclusive; this does
  not reopen past quarters. The refusal envelope is unchanged.

## Goal

Refuse, before it reaches the venue, any fund order whose symbol is a GPU-hour
forward contract code and breaks the desk's contract rules, answering the fund
with an ExecutionReport rejection whose Text(58) names the offending value —
while passing every order that is not a GPU contract through untouched.

## Rules

Rules are evaluated in order and the first refusing rule wins, so the Text(58)
the fund receives is deterministic. `{...}` marks a value substituted from the
order. Offending values in Text(58) retain the existing escaping of control
characters and `=` and the 80-character cap per rendered value.

1. **Only new orders are examined** (never refuses). The gate acts only on
   NewOrderSingle (35=D) from the fund client. Any other message type passes
   through untouched. (No Text(58): this rule never refuses.)

2. **Symbols that are not GPU contracts pass through** (never refuses, checked
   before every rule below). A symbol that does not start with `GPU-` — the
   prefix match is case-sensitive — is not ours: it is passed through unchanged,
   whatever its quantity or price. E.g. `BP` × 100 @ 50.00 reaches the venue
   even though both would break rules 7 and 9. (No Text(58).)

3. **Contract code shape.** The symbol must be exactly
   `GPU-<MODEL>-<REGION>-<YYYY>Q<n>`: four dash-separated fields, the last one
   four digits, then `Q`, then a quarter 1–4 (e.g. `2027Q1`, never `2027Q5` or
   `27Q1`).
   Text(58): `malformed contract code {symbol} (expected GPU-<MODEL>-<REGION>-<YYYY>Q<n>, e.g. GPU-H100-TYO-2027Q1)`
   — e.g. `malformed contract code GPU-H100-TYO (expected GPU-<MODEL>-<REGION>-<YYYY>Q<n>, e.g. GPU-H100-TYO-2027Q1)`.

4. **Listed models.** `<MODEL>` is one of H100, H200, B200, B300, MI300X (exact,
   case-sensitive). Rule 3 runs first, so an unknown model is a membership
   failure, never reported as a malformed code.
   Text(58): `unknown GPU model {model} (contract {symbol}; supported models: H100, H200, B200, B300, MI300X)`
   — e.g. `unknown GPU model Z9 (contract GPU-Z9-TYO-2027Q1; supported models: H100, H200, B200, B300, MI300X)`.

5. **Listed delivery regions.** `<REGION>` is one of TYO, SJC, IAD, FRA, SIN,
   OSA (exact, case-sensitive).
   Text(58): `unknown delivery region {region} (contract {symbol}; supported regions: TYO, SJC, IAD, FRA, SIN, OSA)`
   — e.g. `unknown delivery region XXX (contract GPU-H100-XXX-2027Q1; supported regions: TYO, SJC, IAD, FRA, SIN, OSA)`.

6. **Listed delivery quarter.** First, for MI300X only, refuse delivery after
   2027Q2 in any region. The cutoff applies to the contract's delivery
   quarter, not the date of the order.
   Text(58): `MI300X is delisted after 2027Q2 (contract {symbol})`
   — e.g. `MI300X is delisted after 2027Q2 (contract GPU-MI300X-OSA-2027Q3)`.

   For every model, delivery must not be before the quarter containing the
   desk's current date; the current quarter itself is allowed if listed.
   Text(58): `delivery quarter {quarter} is already past (contract {symbol}; delivery must not be before the current quarter)`
   — e.g. `delivery quarter 2024Q1 is already past (contract GPU-H100-TYO-2024Q1; delivery must not be before the current quarter)`.

7. **Whole 8-GPU node-hours.** OrderQty(38) is a multiple of 8 (GPU-hours in
   whole node-hour lots).
   Text(58): `quantity {quantity} is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)`
   — e.g. `quantity 1001 is not a whole 8-GPU node-hour lot (quantity must be a multiple of 8 GPU-hours)`.

8. **Limit orders only.** An order without Price(44) is a market order and is
   refused; an order with Price(44) is treated as a limit order.
   Text(58): `market order refused: limit orders only, a limit price is required (Price(44) missing)`.

9. **Price band.** Price(44) is USD per GPU-hour and must lie within
   0.10–20.00 inclusive.
   Text(58): `price {price} USD per GPU-hour is outside the allowed band 0.10-20.00 USD per GPU-hour`
   — e.g. `price 250.00 USD per GPU-hour is outside the allowed band 0.10-20.00 USD per GPU-hour`.

10. **The refusal envelope.** When a rule refuses an order: (a) no
    NewOrderSingle carrying that symbol may reach the venue — the order is held
    back before routing, ever after; (b) the fund receives an ExecutionReport
    (35=8) with OrdStatus(39)=8 and ExecType(150)=8, Text(58) exactly the
    wording of the refusing rule (rules 3–9), Symbol(55) the refused symbol,
    and ClOrdID(11) the order's ClOrdID echoed unchanged — the conformance
    harness matches the rejection on tag 11. (Text(58) comes from the refusing
    rule; this rule fixes only the envelope.)

## Acceptance

All ten checks tagged `contract` in `qa/desk_conformance.py` must pass (none
skipped), so the run prints `10/10 passed` and exits 0:

| check name (feature `contract`) | rules exercised |
|---|---|
| a well-formed H100 Tokyo forward reaches the venue | 1, 2, 3–9 all pass |
| every listed model and region is accepted | 4–6 (check runs MI300X/FRA for next quarter, which must be listed) |
| an unknown GPU model is refused, and the fund is told which | 4, 10 (Text(58) contains `Z9`) |
| an unknown delivery region is refused | 5, 10 (Text(58) contains `XXX`) |
| a delivery quarter already past is refused | 6, 10 (Text(58) contains `2024Q1`) |
| a malformed contract code is refused | 3, 10 (Text(58) contains `GPU-H100-TYO`) |
| quantity must be whole 8-GPU node-hours | 7, 10 (Text(58) contains `8`) |
| a price outside 0.10-20.00 USD per GPU-hour is refused | 9, 10 (Text(58) contains `250`) |
| a market order (no price) is refused | 8, 10 (Text(58) contains `price`) |
| symbols that are not GPU contracts pass untouched | 2 (its quantity and price would break rules 7 and 9) |

Command: `python3 qa/desk_conformance.py contract`
(run the demo first with `scripts/desk start`; the script exits 2, not a pass,
when the probe sides are not logged on). The MI300X/FRA fixture expects a
forward for the next quarter at run time: this expectation holds through a
computed delivery of 2027Q2, but conflicts with issue #3 starting at 2027Q3.
Fixed-clock unit tests cover the cutoff independently of the probe date.

The `risk` checks (250,000 USD notional) are a separate feature and are not
part of this acceptance.

## Design

**Seam.** A NEXUM gate on `TransportEvents.MESSAGE_INBOUND`, mounted with
`Scope.client("FUND_X")` — the fund client in `config/desk.yaml`
(fingerprint 115=FUNDX; the conformance probe plays this client) — registered
via `ctx.onGate(...)` from the plugin's `apply(Context)`. In the inbound
waterfall (session → client → routing → destination) the client layer runs
before routing, so a message held back here can never be routed to the venue.
The gate never rewrites an order: accepted orders go through as
`next.apply(flight)` unchanged.

**Refusal path.** On refusal the gate returns `flight.reject(<rule's Text(58)>)`
— per `extending.md`, nothing further runs and the transport does not send it,
which is what keeps the order from the venue. The engine sends nothing on its
own, so the plugin also builds the report of rule 10 and sends it to the fund
with `OutboundPath.toClient(ctx, transport, "FUND_X", "DESK->FUNDX", report)`
(`io.nexum.routing.OutboundPath`).

**Classes.**
- `desk.ContractGatePlugin implements io.nexum.core.Plugin`, name
  `contract-gate` — registers the gate; on refusal, sends the rule-10 report.
- `desk.ContractValidator` — pure rule evaluation: (symbol, quantity, price) in,
  accept or the exact Text(58) out. No FIX session involved, so every rule and
  every wording is unit-testable.

**Registration.** `ContractGatePlugin` is added to `DeskMain.plugins()`
(currently an empty `List.of()`), so the desk loads it at start.

## Out of scope

- The risk limit (250,000 USD notional) — the `risk` conformance checks belong
  to a separate feature; this one neither implements nor breaks them.
- Order cancel/replace requests, and any `GPU-` symbol in a message type other
  than NewOrderSingle.
- Quantities of 0 or negative, and OrdType(40) handling beyond the
  missing-price case of rule 8 (the issue fixes only the multiple-of-8 rule).
- Routing, fills and execution for accepted orders — NEXUM's existing routing
  and the venue handle those.
- Any change to the NEXUM engine or to `qa/desk_conformance.py` (the
  acceptance test is written by people; agents read it, never edit it).
