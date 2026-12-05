# Trading desk UI — issue #4

## Goal

Let a person submit a FUNDX limit order at `http://127.0.0.1:8282` and see, from actual FIX traffic, whether the desk refused it or the simulated GPUX venue filled it.

## Rules

1. **Local screen.** Serve the ticket, contracts and blotter on `127.0.0.1:8282` only. Use large type on a dark background, with visible status words as well as color (green `FILLED`, red `REJECTED`). Label the venue as simulated.
2. **Contracts.** Generate `GPU-<MODEL>-<REGION>-<YYYY>Q<n>` from H100, H200, B200, B300, MI300X × TYO, SJC, IAD, FRA, SIN, OSA. Show the current and next four calendar quarters using the desk host's local date, rolling Q4 into next year's Q1. This is a display window, not a new upper bound on trading. Omit past deliveries; for MI300X only, omit every delivery later than **2027Q2** in every region. Thus, when both quarters are in view, MI300X-OSA appears for 2027Q2 but not 2027Q3; B300-OSA appears for both. These are the listing rules in [`ContractValidator.java`](../../product/src/main/java/desk/ContractValidator.java), not a snapshot of demo symbols.
3. **Ticket.** Offer listed symbols and allow a typed symbol; accept buy/sell, quantity in GPU-hours and limit price in USD per GPU-hour. One submit sends one FIX NewOrderSingle (`35=D`) via the local probe's `harness_send_order`, with a fresh fund `clOrdId`, `symbol`, `side`, `quantity`, `price` and server-set `onBehalfOf=FUNDX` (tag 115). Do not filter out Z9, round 1001 to a lot, clamp 250 to the band, or otherwise substitute UI validation for a desk decision. A probe error is a submission/connection error, not a FIX rejection; do not automatically resubmit an uncertain send.
4. **Header.** Refresh one line from `harness_status`, showing fund/client (FUNDX) and venue/market (GPUX) separately. Show both logged on only when both sides report `loggedOn=true`; distinguish logged off from missing, stale or unavailable status.
5. **Venue.** Only a *newly received* NewOrderSingle in `harness_traffic` (`side=market`, `direction=in`, `35=D`, DESK → GPUX) authorizes execution. For each such simulated limit order, including forwards not entered in the page, call `harness_send_execution` first for a new-order acknowledgement and then for a full fill. Use the **market** ClOrdID(11) from that forward, its symbol and side, its full OrderQty(38) and its Price(44): nothing traded on ack; on fill, last and cumulative quantity equal the order quantity, leaves zero, at the limit price. A ticket click, client send, monitor `PENDING_NEW`, rejection or historical forward never authorizes either call.
6. **One blotter row per fund order**, newest submission first. Show submission time, fund ClOrdID, contract, quantity, limit price, notional (quantity × price, USD) and status. Use the client order traffic for the row; merge reports by fund ClOrdID, not by symbol or proximity in time. A submitted order is `PENDING` until terminal evidence arrives. A forward or ack alone is not a fill. Show `FILLED` within a few seconds on a healthy desk, on receipt of the matching full-fill ExecutionReport. Show `REJECTED` only on a matching fund-side `35=8, 39=8, 150=8`, with its **exact Text(58)** displayed as text. The UI defines no new refusal wording: [contract-gate rules 3–10](contract-gate.md#rules) specify it. Missing evidence stays pending/unknown; repeated polls and page reloads must not create extra rows or executions.

## Acceptance

With the desk and both simulated FIX sessions up, both of the following must pass:

- `python3 qa/desk_conformance.py contract` — unchanged, exit 0, `10/10 passed`. The `contract` checks by name are: **a well-formed H100 Tokyo forward reaches the venue**; **every listed model and region is accepted**; **an unknown GPU model is refused, and the fund is told which**; **an unknown delivery region is refused**; **a delivery quarter already past is refused**; **a malformed contract code is refused**; **quantity must be whole 8-GPU node-hours**; **a price outside 0.10-20.00 USD per GPU-hour is refused**; **a market order (no price) is refused**; **symbols that are not GPU contracts pass untouched**. The existing next-quarter MI300X fixture assumes delivery no later than 2027Q2; do not change that check or weaken the cutoff to reconcile a later run.
- `node qa/desk_ui_demo.mjs` — use the existing Playwright at `~/projects/tantalum/console/node_modules` and visible, **headed** Chrome from `/Applications/Google Chrome.app`. Open the page, confirm both logons, then slowly type/select and submit each buy through the ticket as a person would. For all five cases append the next calendar quarter at runtime to the contract stem below. Wait for and assert the **new order's own row**, including quantity, price and final status; check reason substrings in that row's displayed Text(58), not in a page-wide message. A timeout, missing row or mismatch fails the run.

| Contract stem | GPU-hours | USD/GPU-hour | Required blotter result |
|---|---:|---:|---|
| GPU-H100-TYO | 800 | 2.15 | `FILLED` |
| GPU-B300-OSA | 800 | 3.40 | `FILLED` |
| GPU-Z9-TYO | 800 | 2.15 | `REJECTED`, reason names `Z9` |
| GPU-H200-SJC | 1001 | 3.10 | `REJECTED`, reason names `8` |
| GPU-B200-IAD | 800 | 250.00 | `REJECTED`, reason names `250` |

After all five assertions pass, **hold the visible final blotter for 10 seconds**, then close and exit 0. Neither direct API submissions nor mock reports count as this run.

## Design

- **Browser ↔ local server ↔ fixprobe.** Put a small Python 3 standard-library server and static HTML/CSS/JS under `desk-ui/`; no install, bundler or build step. The browser reads same-origin state and posts tickets. Only the backend calls fixprobe MCP at `http://127.0.0.1:18199/mcp`, using the `tools/call` convention in `qa/desk_conformance.py`. Expose no generic probe proxy, remote host selector or execution endpoint to the browser; accept order mutations only from the local UI origin.
- **Two IDs, two traffic streams.** The existing desk gate runs before routing. A refusal returns to the client with the original tag 11 and never creates a venue order. On a forward the desk mints a different tag 11. The venue worker replies on that wire ID; the blotter consumes `side=client` outbound orders and inbound execution reports under the original fund ID. This avoids guessing which of two identical tickets was filled. The desk journal alone omits refusals, and [the pre-UI health snapshot](../ops/health.md) shows why venue receipt alone cannot mean `FILLED`.
- **No replay.** One backend worker polls regardless of open tabs. Before enabling executions, baseline retained market traffic; never act on orders already present at startup/restart. Track new market wire IDs and ack/fill stage across overlapping polls; ignore duplicate deliveries and FIX resends. Confirm ack before sending the fill. On an ambiguous send, reconcile against observed execution traffic before advancing; never blindly retry. If the probe resets or continuity is lost, report the gap and establish a fresh baseline rather than executing a backlog.
- **Lifecycle.** Extend `scripts/desk start|restart [tree]` to bring up one UI/worker from the selected tree alongside the existing desk; report ready only after it is listening and baselined. Keep its PID/log in the shared runtime directory. `restart` replaces the owned worker rather than adding another; `stop` terminates it and releases 8282 as well as stopping the desk. A port conflict is a visible start failure, not permission to kill an unrelated listener.

## Out of scope

No change to Java, `DeskMain.plugins()`, `config/`, or `qa/desk_conformance.py`. No new FIX session, live venue connection, partial fills, cancels/replaces, historical order recovery or package installation. Notional is a display calculation, not a risk check: neither implementation nor acceptance depends on the independent risk feature.
