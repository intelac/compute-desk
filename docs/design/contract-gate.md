# contract-gate — design

Stage 2 output for `docs/specs/contract-gate.md` (issue `docs/issues/01-contract-gate.md`).
Definition of done: `python3 qa/desk_conformance.py contract` prints `10/10 passed`, exit 0.

## Changes

- 2026-12-05 — [Issue #3](../issues/03-maintenance-b300-osa.md): extend the
  validator's model and region lists with B300 and OSA. Use those same ordered
  lists in the unknown-value diagnostics. Enforce MI300X's last listed
  delivery (2027Q2) in rule 6, not by removing MI300X from the model list.
  The adapter, ExecutionReport fields and plugin registration do not change.

## 1. Context

The fund (`FUND_X`, fingerprint `115=FUNDX`) sends FIX 4.4 NewOrderSingle to the desk's
acceptor on 9980. Today `NewOrderHandler` (NEXUM `io.nexum.routing`) resolves the client,
runs the **client-layer** inbound waterfall, then the routing and destination waterfalls,
mints the desk's wire ClOrdID, journals, and sends to the GPU venue on 9981. The contract
gate mounts in that client layer: it is the last place an order can be stopped before the
desk commits it, and a refusal there means nothing is minted, journalled, or sent —
`NewOrderHandler` returns on `afterClient.rejected()` before any of that. Every rule,
including "pass through what is not ours", is enforced here; nothing downstream changes.

## 2. Components

| class | responsibility |
|---|---|
| `desk.ContractValidator` | Pure rule logic: `(symbol, quantity, price, today)` in → accept, or the exact Text(58) out. Implements spec rules 2–9 in order, first refusal wins. No engine types — no `FixMessage`, no `Context` — so every rule and every wording is unit-testable. Holds the two lists (models, regions) and the quarter/lot/band arithmetic; takes a `java.time.Clock` so "current quarter" is injectable. |
| `desk.ContractGatePlugin implements io.nexum.core.Plugin` | The one NEXUM adapter, name `contract-gate`, `inject() = ["transport"]`. In `apply(Context)`: registers the gate (seam below). On refusal: builds the rule-10 ExecutionReport and sends it to the fund. Deliberately thin — it only translates between FIX and the validator. |
| `ContractGatePlugin.rejection(order, why)` (package-private static) | The rule-10 envelope, verbatim from the verified example in `docs/nexum-cheatsheet.md`: `35=8`, `37=NONE`, `11` echoed, `17=REJ-<uuid>`, `150=8`, `39=8`, `103=99`, `55`, `54`, `38`, `151=0`, `14=0`, `6=0`, `58=why`. |
| `desk.DeskMain` (one-line change) | `plugins()` returns `List.of(new ContractGatePlugin())` instead of `List.of()`. |

Rule order is enforced inside the validator as a fixed sequence: prefix pass-through (2)
→ code shape (3) → model (4) → region (5) → MI300X delivery cutoff, then past
quarter (6) → lot (7) → limit-only (8) → band (9). Rule 3 before 4 is what makes an unknown model a membership failure, never
"malformed". The gate adds rule 1 (`35=D` only) and rule 10 (the envelope).

**Rendering values in Text(58).** QuickFIX/J 2.3.1 puts the probe's doubles on the wire
as `38=1001.0`, `44=250.0`. The validator therefore parses with `BigDecimal` and renders
from the parsed value, never the raw string: `{quantity}` = trailing zeros stripped
(`1001.0` → `1001`, matching the spec example; `1001.5` stays `1001.5`); `{price}` =
always two decimals (`250.0` → `250.00`). Comparisons are `compareTo`, never string
equality, so `1001`, `1001.0` and `1.001E3` behave identically.

## 3. Seam

One gate, registered from the plugin's `apply`:

- **Event / scope:** `ctx.onGate(TransportEvents.MESSAGE_INBOUND, Scope.client("FUND_X"), gate)`
  — the client layer of the inbound waterfall (`Context.onGate(String, Scope, Events.Gate)`).
- **Acts on:** NewOrderSingle only — `"D".equals(flight.message().msgType())`. In this
  engine the client-layer waterfall on `MESSAGE_INBOUND` currently fires only from
  `NewOrderHandler`; the explicit `35=D` check keeps that guarantee ours rather than the
  engine's, so a future handler that runs client waterfalls cannot widen the gate.
- **Passes through untouched:** every non-`D` message; and every `D` whose Symbol(55) is
  absent or does not start with `GPU-` (case-sensitive — `gpu-h100-tyo-2027Q1` is *not*
  ours and passes). Accepted orders are never rewritten: `next.apply(flight)` with the
  original flight.
- **Refusal:** `flight.reject(<refusing rule's Text(58)>)`. Per `extending.md`, nothing
  further runs and the transport does not send it; in `NewOrderHandler` the walk ends
  before the identity is minted, before the journal entry, before the venue send. The
  engine sends nothing on its own, so the plugin also sends the rule-10 report with
  `OutboundPath.toClient(ctx, transport, flight.clientId(), flight.sessionId(), report)`
  (`flight.clientId()` is `FUND_X` — `NewOrderHandler` stamps it via
  `arrival.toClient(clientId)` before the client waterfall; `flight.sessionId()` is
  `DESK->FUNDX`). The report leaves on the outbound waterfall, which our inbound gate
  never sees — no loop.

## 4. Data flow

Accepted (`GPU-H100-TYO-2027Q1` ×8000 @ 2.15):

```
fund(probe)            desk 9980                                    venue 9981
   |                       |                                            |
   |--35=D 55=GPU-H100-...-2027Q1 38=8000 44=2.15-->                     |
   |                       | session layer -> NewOrderHandler           |
   |                       |   resolves 115=FUNDX -> client FUND_X      |
   |                       | CLIENT waterfall (MESSAGE_INBOUND):        |
   |                       |   ContractGatePlugin -> ContractValidator  |
   |                       |     starts GPU- | H100 | TYO | quarter ok  |
   |                       |     8000 % 8 == 0 | 44 present | in band   |
   |                       |   => next.apply(flight)  [unchanged]       |
   |                       | ROUTING + DESTINATION waterfalls           |
   |                       | mint wire ClOrdID, journal, send           |
   |                       |------------------35=D--------------------->|  (11 = desk's minted id)
```

Refused (`GPU-Z9-TYO-2027Q1`, unknown model):

```
fund(probe)            desk 9980                                    venue 9981
   |                       |                                            |
   |--35=D 55=GPU-Z9-TYO-2027Q1 38=8000 44=2.15-->                       |
   |                       | CLIENT waterfall:                          |
   |                       |   validator rule 4 fires                   |
   |                       |   OutboundPath.toClient(report 35=8 ...)   |
   |<--35=8 39=8 150=8 11=<echoed> 55=GPU-Z9-TYO-2027Q1 58=unknown GPU model Z9 ...--|
   |                       |   => flight.reject("unknown GPU model Z9 ...")
   |                       | NewOrderHandler returns: nothing minted,   |
   |                       | journalled, or sent                        |
   |                       X ------------ never any 35=D ------------>  X
```

## 5. Failure modes

- **Malformed code** (`GPU-H100-TYO`, `2027Q5`, `27Q1`, extra fields): refused by rule 3
  with its exact text, which embeds the offending symbol rendered by `Text58Safe`.
- **Symbol absent or not `GPU-`-prefixed** (including lowercase `gpu-`): passes through —
  not ours; routing and the venue keep today's behaviour (unresolvable fingerprints still
  surface as `RoutingEvents.RULE_UNMATCHED`). The gate never widens its net.
- **Quantity(38) absent or unparsable on a `GPU-` order:** fail *closed* — refused under
  rule 7, `{quantity}` the raw wire string, or `none` when the tag is absent. Letting an
  unparsable GPU order through would be a bypass of rule 7; throwing would drop it
  silently. (Spec leaves 0 and negative quantities out of scope: `0 % 8 == 0`, so they
  pass as written — pinned by a unit test so the choice stays visible.)
- **Price(44) absent:** rule 8, fixed text. **Price present but unparsable:** refused
  under rule 9 with the raw value named. Both deterministic.
- **Clock:** the validator takes a `Clock` (production: `Clock.systemDefaultZone()`).
  For MI300X, compare the shape-checked, fixed-width `YYYYQn` to `2027Q2` in
  calendar order before consulting the clock. If later, return `MI300X is delisted
  after 2027Q2 (contract {symbol})` using the existing `Text58Safe` symbol rendering.
  Otherwise the usual `year*4 + (q-1)` check rejects past delivery for every model;
  the current quarter itself is allowed.
- **The gate must never throw.** `OrderPipeline.dispatch` runs inside
  `Context.emit`, which catches a listener's `RuntimeException`, logs it, and moves on —
  the order would vanish with no report to anyone. So the validator is *total* over its
  inputs (nulls and garbage included) and unit tests pin that.
- **What each side sees.** Refused: only the 35=8 envelope (rule 10); the harness matches
  it on tag 11, which is echoed unchanged. Forwarded: exactly what the desk does today;
  the venue sees the desk's *minted* ClOrdID (`wireIds().forOrder()`), which is why the
  harness matches forwards on symbol and the echo applies only to the fund side.
- **Neighbours.** The future risk gate mounts the same seam; registration order in
  `DeskMain.plugins()` decides nesting. This gate passes well-formed GPU orders through
  untouched, so the `risk` checks (160000 refused by *risk*, 116000 forwarded) are
  unaffected. This feature neither implements nor edits `qa/desk_conformance.py`.

## 6. Test plan

Unit (`product/src/test/java/desk/`, JUnit 5, already in `product/pom.xml`):

- `ContractValidatorTest` — one group per rule, boundaries inclusive:
  - pass-through: no `GPU-` prefix (incl. lowercase, absent symbol) accepts whatever
    quantity/price (`BP` ×100 @ 50);
  - shape: field count, `YYYY` width, `Q<n>` range, each with the spec's exact Text(58);
  - models: H100/H200/B200/B300/MI300X accepted for a listed quarter, `Z9` refused;
  - regions: TYO/SJC/IAD/FRA/SIN/OSA accepted, `XXX` refused;
  - MI300X: 2027Q2 accepted, 2027Q3 and 2028Q1 refused with the delisting text;
    an expired MI300X quarter still fails the past-quarter check. Other listed
    models can trade past the cutoff, subject to the existing rules;
  - quarter: current and next accepted, one quarter past refused (fixed `Clock`, e.g.
    2026-12-05 → 2026Q4 ok, 2026Q3 refused);
  - lots: 8/8000 ok, 1001/1000.5 refused (`{quantity}` rendered `1001`); 0 documented as
    passing the rule as written;
  - limit-only: missing 44 → the fixed rule-8 text; band: 0.10 and 20.00 ok, 0.05/20.01/250
    refused (`{price}` rendered `250.00`);
  - totality: null/garbage inputs return a verdict, never throw;
  - ordering: `GPU-Z9-TYO` (bad shape *and* bad model) reports shape, never model.
- `ContractGatePluginTest` — `rejection()` produces `35=8`, `39=8`, `150=8`, echoed `11`,
  `55` and `58`; the gate lambda passes non-`D` and non-`GPU` messages untouched
  (asserted via the `next` spy) and rejects a bad `GPU-` order with the validator's text.

End to end — the acceptance itself, `python3 qa/desk_conformance.py contract` after
`scripts/desk start` (exits 2 if the probe sides are not logged on):

| conformance check | proves |
|---|---|
| well-formed H100 Tokyo reaches the venue | seam wiring, rules 1–9 accept path |
| every listed model and region is accepted | rules 4, 5 |
| unknown model / region refused | rules 4/5 + 10: no venue copy, Text(58) names it |
| past quarter refused | rule 6 + 10 across a run-time-computed "now" |
| malformed code refused | rule 3 + 10 |
| quantity 1001 refused | rule 7 + 10 (Text contains `8`) |
| price 250 refused | rule 9 + 10 (Text contains `250`) |
| market order refused | rule 8 + 10 |
| `BP` ×100 @ 50 forwarded | rule 2 precedence over 7 and 9 |
