# Compute Desk: 90-second video storyboard and script

No AI voice. Yi introduces it, live or recorded. Every shot carries a burned-in English subtitle (the line in **bold**), so the video also works silent.

Structure (organizers' suggestion): problem 10 s, solution 10 s, factory 35 s, product 25 s, ready to ship 10 s. The climax is the requirement change (issue #3).

| Time | Part | Shot | Subtitle (on screen) |
|---|---|---|---|
| 0:00–0:04 | card | Compute Desk  GPU compute that Wall Street can order direct | **CME and ICE have announced GPU compute futures. Wall Street wants to trade compute.** |
| 0:04–0:09 | THE PROBLEM | Funds · banks  trade through FIX   ✕   GPU capacity  boug | **But funds trade through FIX, and most GPU capacity is still bought on web consoles.** |
| 0:09–0:14 | THE SOLUTION | Fund · AI company  its own trading system nothing to inst | **Compute Desk lets any broker offer GPU compute futures to institutional clients tomorrow** |
| 0:14–0:17 | TANTALUM | evidence/2026-12-05T05-14-55-317Z.png | **Built today by Tantalum, our own agent runtime. Not a wrapper around someone else's agent.** |
| 0:17–0:21 | THE FACTORY | Router agent  reads the issue · never writes code · event- | **One router agent hands each SDLC stage to a subagent** |
| 0:21–0:24 | 3 CODE · 4 QA | evidence/sub-t217-0-top.png, evidence/sub-t521-0-end.png | **Code, then QA against human-written FIX tests: 4/12 → 10/10** |
| 0:24–0:28 | 5 REVIEW | evidence/2026-12-05T05-56-53-734Z.png | **The reviewer agent caught a real FIX injection. Fixed and re-tested.** |
| 0:28–0:31 | 8 REQUIREMENT CHANGE | # Maintenance: list B300 and the Osaka region, # | **Then the requirements changed: add B300 and Osaka, delist MI300X** |
| 0:31–0:34 | 8 MAINTAIN · subagent | evidence/sub-t800-0-end.png | **Impact, plan, code, regression, review, release: under 10 minutes** |
| 0:34–0:37 | TEAMMATE'S LAPTOP · 1 SPEC | run/video/team/c-spec-doc.png | **Same factory on my teammate's laptop: a spec subagent writes versioned requirements** |
| 0:37–0:42 | 2 DESIGN · 4 SUBAGENTS IN PARALLEL | run/video/team/c-design4.png | **Four specialist subagents design at once: FIX and venue, risk, platform, QA** |
| 0:42–0:46 | INDEPENDENT REVIEWER · TRAJECTORY | run/video/team/c-reviewer-traj.png | **An independent reviewer agent checks all six design docs. Every turn is on the timeline.** |
| 0:46–0:49 | ROUTER · STAGE GATE | run/video/team/c-stage-status.png | **The router holds code until a person approves the business rules** |
| 0:49–0:54 | 3 CODE · 4 SUBAGENTS + NEW REQUIREMENT | run/video/team/c-req.png | **Four agents build in parallel. A new requirement arrives mid-build.** |
| 0:54–0:57 | SUPERAGENT | run/video/team/c-queued.png | **The router queues it alongside. None of the four running tasks stops.** |
| 0:57–1:00 | OVERVIEW | run/video/team/overview-working4.png | **One overview: who is working, who is idle, what is done** |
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

## Spoken script for the video (Yi), about 214 words, timed to the current draft

**[0:00]** CME and ICE have announced GPU compute futures. Wall Street wants to trade compute. But funds trade through FIX, and most GPU capacity is still bought on web consoles.

**[0:09]** Compute Desk is a pre-trade risk gateway that brokers plug into their existing FIX system. It lets any broker offer GPU compute futures to institutional clients tomorrow. Tantalum, our own agent runtime, built it.

**[0:17]** A router agent hands each stage to a subagent. QA runs FIX tests people wrote first. The reviewer caught a real injection bug.

**[0:28]** When the exchange changed its rules, the factory shipped the change in under ten minutes.

**[0:34]** On my teammate's laptop, the same factory ran the same brief. A spec agent wrote the requirements. Four specialists designed in parallel, and an independent reviewer checked every design.

**[0:49]** Then four agents coded at once. A new requirement arrived mid-build, and the router slotted it in without stopping anyone.

**[1:00]** And at 16:51 I asked to see every FIX message. It was live at 18:09. Every step is in a journal you can replay.

**[1:06]** Here's the product. A fund sends orders. Good ones fill. Bad ones never reach the exchange, and the desk tells the fund exactly why. Every FIX message is there to inspect.

**[1:23]** Deployed, tested and health-checked by the factory. Compute Desk.

## Still to do

- Swap the FIX message stream shot for the released build once issue #6 ships, and put the measured feedback-to-release minutes on the user-requirement card.
- Yi records the voice-over; `video/assemble.swift` can lay it under the frames.
