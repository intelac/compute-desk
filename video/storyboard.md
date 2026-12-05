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
| 0:56–1:00 | SAME WORKFLOW · ANOTHER PROJECT | run/video/team/c-design4.png | **The same Tantalum workflow on another project: four specialist subagents at once** |
| 1:00–1:03 | REQUIREMENT FROM A USER | 16:51  teammate, looking at the desk:        "I just want t | **A real user asked for a change at 16:51. Live at 18:09, every step journaled.** |
| 1:03–1:06 | FACTORY REPORT | run/factory-report.png | **Read from the journal: 35 subagent runs, 1,139 model calls, 15 human messages** |
| 1:06–1:10 | THE PRODUCT · broker desk on :8282 | run/video/desk/004.png | **A fund sends orders over FIX. Good ones fill. One over the $250,000 limit is refused.** |
| 1:10–1:13 | THE PRODUCT | run/video/desk/010.png | **B300 in Osaka trades now: the rule change the factory shipped this afternoon** |
| 1:13–1:17 | CLIENT · BROKER DESK VIEW | run/video/desk6/rel-top-3.png | **Bad contracts never reach the exchange. The desk tells the fund exactly why.** |
| 1:17–1:23 | BROKER DESK VIEW · FIX message stream | run/video/desk6/rel-detail.png | **Every FIX message in and out, newest first. Click one to see every tag.** |
| 1:23–1:26 | READY TO SHIP | docs/deployments.md   (written by the deploy agent) 2026-12 | **Deployed, smoke-tested and health-checked by the factory** |
| 1:26–1:30 | card | Compute Desk  built by Tantalum · replayable · runs on your | **Compute Desk · github.com/intelac/compute-desk** |

## The pitch (say this in the live demo, about 25 seconds)

GPU compute is becoming a commodity. CME and ICE have announced compute futures. But to trade them, every broker needs pre-trade risk rules for GPU contracts: which chips, which regions, when a chip is retired. And those rules change every few months.

Compute Desk is a pre-trade risk gateway that brokers plug into their existing FIX system. A fund sends an order as usual. Compute Desk checks it and passes only compliant orders to the exchange.

The real product is the factory behind it. When the exchange changes a rule, Tantalum turns that change into tested, reviewed, auditable code. Today it took under ten minutes.

Who pays: the broker. Who orders: the broker's clients, funds and AI companies.

## Spoken script for the video (Yi), about 217 words, timed to the current draft

**[0:00]** Compute is becoming a commodity. CME and ICE have announced GPU compute futures. But institutions trade through FIX, and most GPU capacity is still bought on web consoles.

**[0:09]** Compute Desk is the pre-trade risk gateway that lets any broker offer GPU compute futures to institutional clients tomorrow.

**[0:14]** And we didn't hand-write it. Tantalum, our AI software factory, built it.

**[0:16]** A requirement comes in, and the router agent opens a subagent for each stage. Requirements, design and code, with two features built in parallel. QA runs FIX tests people wrote first. The reviewer caught a real injection bug and sent it back. A person approved the merge, and it went live with twelve of twelve checks. Then the market changed: MI300X delisted, B300 listed. Live again in under ten minutes.

**[0:46]** Underneath is an event-driven core. Agents wake on events and cost nothing while idle. Every step is journaled, so work survives a crash and every decision can be audited and replayed, on any model.

**[1:00]** At 16:51 I asked for a new feature: see every FIX message. It was live at 18:09.

**[1:06]** Here's the product. A fund sends orders. Good ones fill. Bad ones never reach the exchange, and the desk says exactly why.

**[1:23]** Every rule change becomes tested, reviewed, auditable code, fast. That's Compute Desk, built by Tantalum.

## Still to do

- Swap the FIX message stream shot for the released build once issue #6 ships, and put the measured feedback-to-release minutes on the user-requirement card.
- Yi records the voice-over; `video/assemble.swift` can lay it under the frames.
