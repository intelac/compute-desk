# Compute Desk health — 2026-12-05

**Both FIX sessions were up; none of the eight forwarded orders had a venue acknowledgement.** The fund submitted 22 distinct orders: eight reached GPUX and the fund received a contract-gate rejection for each of the other 14. One forward exceeded the separate $250,000 risk limit.

**Observation window (UTC):** `2026-12-05T06:06:36Z` (deployment restart) through `2026-12-05T06:08:57.856Z` (monitor session snapshot). Deployment record: `0f057b6` on `main`; build source `4e427d9`, target merge `37645f7`. `run/desk.out` reports one desk plugin. The deployment's 10/10 contract smoke and 11/12 full conformance are context, not the source of the counts below. No restart, test orders or conformance rerun during observation.

## Sessions and order flow

| Session (desk perspective) | Status at cutoff | FIX evidence (selected tags) |
|---|---|---|
| `DESK->FUNDX`, acceptor | Logged on; next send/receive **19/27** | Fund logon `35=A 49=FUNDX 56=DESK 34=1 141=Y`; latest fund heartbeat `35=0 34=26 52=20261205-06:08:30.411`. |
| `DESK->GPUX`, initiator | Logged on; next send/receive **13/6** | Venue logon `35=A 49=GPUX 56=DESK 34=1 141=Y`; latest venue heartbeat `35=0 34=5 52=20261205-06:08:38.246`. |

Both event logs show logon at 06:06:38 UTC. The message logs under `run/logs/DESK-to-{FUNDX,GPUX}/` have contiguous tag 34 in each direction from the reset logons through the monitor's next sequence numbers minus one. No post-logon logout, resend or sequence gap was visible in this window.

| Outcome | Orders | Evidence from the receiving counterparty |
|---|---:|---|
| Forwarded to GPUX | 8 | Venue received `35=D 49=DESK 56=GPUX`, `34=2` through `34=9`, wire IDs `O0000049`–`O0000056`. Four `55=GPU-H100-TYO-2027Q1`, two `55=GPU-MI300X-FRA-2027Q1`, two non-GPU pass-throughs `55=BP`. |
| Refused: unknown model | 2 | `58=unknown GPU model Z9 …` |
| Refused: unknown region | 2 | `58=unknown delivery region XXX …` |
| Refused: expired quarter | 2 | `58=delivery quarter 2024Q1 is already past …` |
| Refused: malformed code | 2 | `58=malformed contract code GPU-H100-TYO …` |
| Refused: not a whole node-hour lot | 2 | `58=quantity 1001 is not a whole 8-GPU node-hour lot …` |
| Refused: price outside band | 2 | `58=price 250.00 USD per GPU-hour is outside the allowed band …` |
| Refused: market order / missing limit price | 2 | `58=market order refused: limit orders only, a limit price is required (Price(44) missing)` |

The refusal evidence is fund-side receipt of `35=8 39=8 150=8`; ellipses mark shortened Text(58). Each report echoed a distinct submitted tag 11 (e.g. `11=QA-150654-2` for Z9). None of those IDs maps to a venue send. The retained fixprobe `traffic` views on port 18199 cover application traffic **06:06:54.640–06:07:00.321** across the two sides, not a continuous session history. The **window totals** come from reconciling those views with both complete post-reset message sequences and the journal's client-to-wire ID mapping: **22 = 8 + 14**, with no unmatched or double-counted order.

## Journal and anomalies

The daily journal `run/journal/orders-2026-12-05.journal` had 56 records; 48 predate this deployment. The eight new `created` records run from **06:06:54.768 to 06:07:00.319 UTC**, contiguous with the last prior wire ID `O0000048`. No later state or execution record appeared by cutoff. `run/journal/checkpoint` contains `2026-12-05`. The gaps in journalled fund sequence numbers (`wireIn` 4–10 and 14–20 absent) correspond exactly to the 14 gate refusals: the gate returns before order creation. The journal is not a refusal ledger.

| Finding | Observation |
|---|---|
| Missing venue acknowledgements | Monitor `127.0.0.1:8181/api/orders` at 06:08:43.238 UTC: all eight `PENDING_NEW`, zero reports and no venue order ID. `/api/anomalies` flagged all eight **CRITICAL `stuck-pending`** after 10–13 s. GPUX sent only `35=A` and `35=0` through cutoff, no `35=8`. A venue receive is not an acceptance or fill; the reason for no reply is not established by the wire. |
| Known over-limit forward | Venue received `35=D 11=O0000055 38=160000 44=2.15`: **$344,000**, above $250,000, with no fund refusal. The contract gate does not enforce the separate notional limit. `11=O0000056 38=116000 44=2.15` was **$249,400**, below it. |

## Latency

Elapsed wall-clock milliseconds between FIX **SendingTime(52)** on the fund's `35=D` and the desk's outbound message. Forward pairs use the journal ID mapping; refusal pairs use echoed tag 11. These are send-to-send observations, **not** network round trips, isolated gate CPU time or venue receipt timestamps.

| Endpoint on desk outbound side | UTC sample window (first input to last output) | Matched pairs | Median | Min–max |
|---|---|---:|---:|---:|
| `35=D` to GPUX | 06:06:54.640–06:07:00.321 | 8 | 4 ms | 3–171 ms |
| `35=8 39=8` back to FUNDX | 06:06:55.069–06:06:59.883 | 14 | 3 ms | 2–20 ms |

The first forward (`O0000049`) accounts for the 171 ms maximum: fund `52=20261205-06:06:54.640` → desk `52=20261205-06:06:54.811`; the other seven took 3–5 ms. This short QA burst is not a sustained-load benchmark. **Venue acknowledgement latency is unavailable (0 completed pairs)**; neither pending age nor session uptime measures it.
