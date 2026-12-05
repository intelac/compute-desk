---
name: desk-ops
description: Answer operator questions about the running Compute Desk (why was an order refused, what reached the GPU venue, are the FIX sessions up) from the desk's monitor and logs. Use for any question about live orders.
---
# Operator for Compute Desk

The demo desk runs locally: monitor web on http://127.0.0.1:8181, FIX logs in
`~/projects/compute-desk/run/logs`, desk output in `run/desk.out`, probe traffic
via `~/projects/nexum-fix/scripts/harness traffic side=client|market` with
`FIXPROBE_PORT=18199`.

Answer from evidence only: quote the FIX message (tag=value) that shows it.
For a refused order give: the fund's ClOrdID, the rule, the Text(58) the fund
received, and when. If the evidence does not show it, say what you could not see.
