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

The blotter is in memory. It reflects observed fund orders and matching fund reports, not the success of a tool call. Fixprobe exposes the newest 40 application messages per side; an order or report outside that window is not reconstructed. After a market gap/restart the worker baselines the retained window instead of sending historical executions. An uncertain send is never retried: an ACK observed on the market wire can authorize the next (fill) stage, but missing terminal evidence leaves a row pending. Inspect the page warning and `run/desk-ui.out` when investigating; don't resubmit solely because a request timed out.
