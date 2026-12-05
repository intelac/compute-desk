# Compute Desk: 90-second video storyboard and script

No AI voice. Yi introduces it, live or recorded. Every shot carries a burned-in English subtitle (the line in **bold**), so the video also works silent.

Structure (organizers' suggestion): problem 10 s, solution 10 s, factory 35 s, product 25 s, ready to ship 10 s. The climax is the requirement change (issue #3).

| Time | Part | Shot | Subtitle (on screen) |
|---|---|---|---|
| 0:00–0:04 | card | Compute Desk  GPU compute that Wall Street can order direct | **CME and ICE have announced GPU compute futures. Wall Street wants to trade compute.** |
| 0:04–0:09 | THE PROBLEM | Funds · banks  trade through FIX   ✕   GPU capacity  boug | **But funds trade through FIX, and most GPU capacity is still bought on web consoles.** |
| 0:09–0:14 | THE SOLUTION | Fund · AI company  its own trading system nothing to inst | **Compute Desk lets any broker offer GPU compute futures to institutional clients tomorrow** |
| 0:14–0:16 | TANTALUM | evidence/2026-12-05T05-14-55-317Z.png | **Built by Tantalum: our own AI software factory, not a wrapper around someone else's agent** |
| 0:16–0:56 | HOW TANTALUM WORKS |  | **(animated flow)** |
| 0:56–1:00 | IN OUR PROJECT · MANY SESSIONS, ONE MAIN WINDOW | run/video/team/c-design4.png | **Many sessions in parallel, none lost: you talk to one super agent, it tracks every subagent.** |
| 1:00–1:08 | HOW TANTALUM WORKS |  | **(animated flow)** |
| 1:08–1:10 | REQUIREMENT FROM A USER | 16:51  teammate, looking at the desk:        "I just want t | **A real user asked for a change at 16:51. Live at 18:09, every step journaled.** |
| 1:10–1:13 | THE PRODUCT · broker desk on :8282 | run/video/desk/004.png | **A fund sends orders over FIX. Good ones fill. One over the $250,000 limit is refused.** |
| 1:13–1:16 | THE PRODUCT | run/video/desk/010.png | **B300 in Osaka trades now: the rule change the factory shipped this afternoon** |
| 1:16–1:19 | CLIENT · BROKER DESK VIEW | run/video/desk6/rel-top-3.png | **Bad contracts never reach the exchange. The desk tells the fund exactly why.** |
| 1:19–1:24 | BROKER DESK VIEW · FIX message stream | run/video/desk6/rel-detail.png | **Every FIX message in and out, newest first. Click one to see every tag.** |
| 1:24–1:27 | READY TO SHIP | docs/deployments.md   (written by the deploy agent) 2026-12 | **Deployed, smoke-tested and health-checked by the factory** |
| 1:27–1:30 | card | Compute Desk  built by Tantalum · replayable · runs on your | **Compute Desk · github.com/intelac/compute-desk** |

## The pitch (say this in the live demo, about 25 seconds)

GPU compute is becoming a commodity. CME and ICE have announced compute futures. But to trade them, every broker needs pre-trade risk rules for GPU contracts: which chips, which regions, when a chip is retired. And those rules change every few months.

Compute Desk is a pre-trade risk gateway that brokers plug into their existing FIX system. A fund sends an order as usual. Compute Desk checks it and passes only compliant orders to the exchange.

The real product is the factory behind it. When the exchange changes a rule, Tantalum turns that change into tested, reviewed, auditable code. Today it took under ten minutes.

Who pays: the broker. Who orders: the broker's clients, funds and AI companies.

## Spoken script for the video (Yi), about 268 words, timed to the current draft

**[0:00]** Compute is becoming a commodity. CME and ICE have announced GPU compute futures. But institutions trade through FIX, and most GPU capacity is still bought on web consoles.

**[0:09]** Compute Desk is the pre-trade risk gateway that lets any broker offer GPU compute futures tomorrow. Tantalum, our AI software factory, built it.

**[0:16]** Here's how. A requirement arrives. The router agent opens a session and plans eight stages, and each stage gets its own session with its own subagents.

**[0:20]** A spec subagent writes ten testable rules. An architect designs it. A coder builds it. Two more features run in parallel, each in its own worktree.

**[0:34]** A QA subagent runs FIX tests people wrote first: four of twelve became ten of ten.

**[0:39]** A read-only reviewer caught a real injection bug. The router sent it back for a fix and a re-test.

**[0:44]** A person approved the merge, and it went live with twelve of twelve checks. An ops subagent watches its health.

**[0:52]** Then the market changed: MI300X delisted, B300 listed. A maintainer subagent shipped it in under ten minutes.

**[0:56]** In our project, many sessions run in parallel and none get lost: you talk to one super agent, and it tracks every subagent for you.

**[1:00]** Underneath, an event-driven core: events wake agents, idle agents cost nothing, and every turn is journaled and replayable.

**[1:08]** At 16:51 I asked for a new feature. It was live at 18:09.

**[1:10]** Here's the product. A fund sends orders. Good ones fill. Bad ones never reach the exchange, and the desk says exactly why.

**[1:24]** Every rule change becomes tested, reviewed, auditable code, fast. That's Compute Desk, built by Tantalum.

## Still to do

- Swap the FIX message stream shot for the released build once issue #6 ships, and put the measured feedback-to-release minutes on the user-requirement card.
- Yi records the voice-over; `video/assemble.swift` can lay it under the frames.
