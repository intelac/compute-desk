# Compute Desk: 90-second video storyboard and script

No AI voice. Yi introduces it, live or recorded. Every shot carries a burned-in English subtitle (the line in **bold**), so the video also works silent.

Structure (organizers' suggestion): problem 10 s, solution 10 s, factory 35 s, product 25 s, ready to ship 10 s. The climax is the requirement change (issue #3).

| Time | Part | Shot | Subtitle (on screen) |
|---|---|---|---|
| 0:00–0:04 | card | Compute Desk  GPU compute that Wall Street can order direct | **CME and ICE have announced GPU compute futures. Wall Street wants to trade compute.** |
| 0:04–0:09 | THE PROBLEM | Funds · banks  trade through FIX   ✕   GPU capacity  boug | **But funds trade through FIX, and most GPU capacity is still bought on web consoles.** |
| 0:09–0:14 | THE SOLUTION | Fund · AI company  its own trading system nothing to inst | **Compute Desk lets any broker offer GPU compute futures to institutional clients tomorrow** |
| 0:14–0:16 | TANTALUM | evidence/2026-12-05T05-14-55-317Z.png | **Built today by Tantalum, our own agent runtime. Not a wrapper around someone else's agent.** |
| 0:16–0:38 | HOW TANTALUM WORKS |  | **(animated flow)** |
| 0:38–0:41 | 8 REQUIREMENT CHANGE | # Maintenance: list B300 and the Osaka region, # | **Then the requirements changed: add B300 and Osaka, delist MI300X** |
| 0:41–0:44 | 8 MAINTAIN · subagent | evidence/sub-t800-0-end.png | **Impact, plan, code, regression, review, release: under 10 minutes** |
| 0:44–0:49 | TEAMMATE'S LAPTOP · 4 DESIGN SUBAGENTS IN PARALLEL | run/video/team/c-design4.png | **Same factory on my teammate's laptop: four specialist subagents design at once** |
| 0:49–0:52 | INDEPENDENT REVIEWER · TRAJECTORY | run/video/team/c-reviewer-traj.png | **An independent reviewer agent checks all six design docs. Every turn is on the timeline.** |
| 0:52–0:57 | 3 CODE · 4 SUBAGENTS + NEW REQUIREMENT | run/video/team/c-req.png | **Four agents build in parallel. A new requirement arrives mid-build.** |
| 0:57–1:00 | SUPERAGENT | run/video/team/c-queued.png | **The router queues it alongside. None of the four running tasks stops.** |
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

## Spoken script for the video (Yi), about 202 words, timed to the current draft

**[0:00]** CME and ICE have announced GPU compute futures. Wall Street wants to trade compute. But funds trade through FIX, and most GPU capacity is still bought on web consoles.

**[0:09]** Compute Desk is a pre-trade risk gateway that brokers plug into their existing FIX system. Tantalum, our own agent runtime, built it.

**[0:16]** Here's how Tantalum works. A super agent plans each requirement and hands every stage to a subagent, some in parallel. The reviewer finds a bug: it goes back for a fix. A new requirement mid-build: one more task, nothing restarts. A person approves, the factory deploys, and every step lands in a journal you can replay.

**[0:38]** When the exchange changed its rules, the factory shipped the change in under ten minutes.

**[0:44]** On my teammate's laptop, the same factory ran four specialists in parallel, an independent reviewer checked every design, and a new requirement slotted in mid-build.

**[1:00]** And at 16:51 I asked to see every FIX message. It was live at 18:09.

**[1:06]** Here's the product. A fund sends orders. Good ones fill. Bad ones never reach the exchange, and the desk tells the fund exactly why. Every FIX message is there to inspect.

**[1:23]** Deployed, tested and health-checked by the factory. Compute Desk.

## Still to do

- Swap the FIX message stream shot for the released build once issue #6 ships, and put the measured feedback-to-release minutes on the user-requirement card.
- Yi records the voice-over; `video/assemble.swift` can lay it under the frames.
