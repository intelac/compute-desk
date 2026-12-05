# Give the desk a screen: a trading desk page for GPU-hour forwards

Today Compute Desk only speaks FIX. A fund manager, a judge, or anyone checking
our work cannot see it do anything. Build a web page where a person can watch
the desk trade and refuse orders.

## What the page shows (http://127.0.0.1:8282)

- **Contracts**: the listed GPU-hour forwards, built from the same rules the gate
  uses (models x regions x the next delivery quarters), so B300 and OSA appear and
  MI300X does not after 2027Q2.
- **Order ticket**: contract, side, quantity (GPU-hours), limit price (USD per
  GPU-hour). Submitting it sends a real FIX NewOrderSingle into the desk as the
  fund FUNDX, through the probe (fixprobe MCP on 127.0.0.1:18199,
  `harness_send_order` with onBehalfOf FUNDX).
- **Blotter**, newest first, one row per order: time, ClOrdID, contract, qty,
  price, notional, and status: `REJECTED` with the desk's Text(58) reason, or
  `FILLED` once the venue fills it.
- A one-line header: both FIX sessions logged on or not (`harness_status`).

## The venue

The probe also plays the GPU venue. The page's backend acts as a simple venue:
every order the desk forwards to the venue (`harness_traffic` side market, 35=D)
is acknowledged and then filled in full at its limit price with
`harness_send_execution`. So an accepted order goes PENDING -> FILLED on the
screen within a few seconds, and a refused one shows REJECTED with the reason.

## Constraints

- New directory `desk-ui/`. No build step and no packages to install: one small
  server (Python 3 standard library is fine) plus static HTML/CSS/JS.
- Does not change the desk's Java code, `config/`, or `qa/desk_conformance.py`.
- Readable on a projector: large type, dark background, green FILLED, red REJECTED.
- `scripts/desk start|restart` also starts the page; `scripts/desk stop` stops it.

## Done when

1. `python3 qa/desk_conformance.py contract` still passes.
2. A Playwright script `qa/desk_ui_demo.mjs` opens the page in a **visible**
   (headed) Chrome, slowly enters orders through the ticket the way a person
   would, and asserts what appears in the blotter:
   - GPU-H100-TYO, next quarter, 800 @ 2.15 -> FILLED
   - GPU-B300-OSA, next quarter, 800 @ 3.40 -> FILLED (issue #3)
   - GPU-Z9-TYO -> REJECTED, reason names Z9
   - GPU-H200-SJC, 1001 GPU-hours -> REJECTED, reason names 8
   - GPU-B200-IAD @ 250.00 -> REJECTED, reason names 250
   It exits 0 when all rows match and leaves the window open for 10 s at the end.
   Run it with: `node qa/desk_ui_demo.mjs` (Playwright from
   ~/projects/tantalum/console/node_modules, browser: /Applications/Google Chrome.app).
