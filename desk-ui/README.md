# Compute Desk screen

This is a local demo venue, not a read-only monitor. While the UI process runs, its single worker answers new DESK → GPUX limit orders, **including those from conformance**, whether or not a tab is open. The backend only calls fixprobe on `127.0.0.1:18199`. The ticket is for FUNDX; there is no endpoint or account selector.

**Offline development** (from the worktree root):

```sh
python3 -B -m unittest discover -s desk-ui -v
bash -n scripts/desk
bash desk-ui/test_lifecycle.sh
node --check desk-ui/desk.js
node --check qa/desk_ui_demo.mjs
```

**Live QA only**, with exclusive ownership of the shared desk: build the selected tree's product jar as usual. Use **that tree's** `scripts/desk restart` (or `start` if stopped). It uses the selected jar and UI source, main's config and shared `run/` for logs/PID files. Readiness on `http://127.0.0.1:8282/ready` requires a baseline and both sessions logged on. `scripts/desk stop` stops the owned UI and desk, not the shared fixprobe. An occupied UI port is an error; no listener is killed by port.

Open `http://127.0.0.1:8282`. Run `python3 qa/desk_conformance.py contract`, then `node qa/desk_ui_demo.mjs` for the five-ticket headed Chrome check. Both commands send simulated FIX orders. No UI dependency installation or build is required.

**Wire evidence.** In the local `nexum-fix/fixprobe` source, `CounterpartyHarness.record` stores QuickFIX/J `Message.toString()` and a millisecond timestamp. `HarnessTools.Traffic.call` puts those captures (newest 40 application messages, oldest first) in `side, messages[{at,direction,msgType,raw}]`. `McpServer.callTool` returns that data as `structuredContent`; the JSON writer escapes SOH as `\u0001`. Only the separate `content[].text` rendering replaces SOH with `|`. The worker reads only the structured raw message: a pipe in a real symbol or Text(58) is data, and a pipe-delimited display string is not evidence. `HarnessMessages` supplies the order/ACK/fill fields; the desk translates reports back to the fund's tag 11 and the contract gate supplies rejection Text(58).

**Blotter.** Each newly observed original fund order gets its own in-memory row, even if its ClOrdID was used before. Repeated captures in overlapping polls are not new orders. A report needs a matching fund ID and a unique instance consistent with its echoed order terms and any observed venue OrderID. The latest row and the only pending row are not necessarily the right one. Ambiguous reports stay unassigned. An order or report missed outside the 40-message window is not reconstructed.

**Interrupted venue.** After a market gap, restart, or execution-tool failure (including logoff during dispatch), drop outstanding work and baseline the retained market window. On a lost RPC reply, stop the batch immediately; only a fresh logged-on status and overlapping traffic can reconcile the uncertain ACK. A non-resend, matching wire ACK is required for a fill. No uncertain stage is retried. Inspect the page warning and `run/desk-ui.out`; don't resubmit solely because a request timed out.

**Uncertain stop.** If `scripts/desk` cannot verify a tracked process, it fails rather than signalling it, claiming it stopped or replacing its tracking. Inspect `run/{desk-ui,desk}.{pid,owner}` and the process identity before attempting recovery.
