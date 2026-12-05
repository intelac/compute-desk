# Compute Desk: 90-second video storyboard and script

No AI voice. Yi introduces it, live or recorded. Every shot carries a burned-in English subtitle (the line in **bold**), so the video also works silent.

Structure (organizers' suggestion): problem 10 s, solution 10 s, factory 35 s, product 25 s, ready to ship 10 s. The climax is the requirement change (issue #3).

| Time | Part | Shot | Subtitle (on screen) |
|---|---|---|---|
| 0:00–0:05 | card | Compute Desk  GPU compute that Wall Street can order direct | **CME and ICE have announced GPU compute futures. Wall Street wants to trade compute.** |
| 0:05–0:10 | THE PROBLEM | Funds · banks  trade through FIX   ✕   GPU capacity  boug | **But funds trade through FIX, and most GPU capacity is still bought on web consoles.** |
| 0:10–0:15 | THE SOLUTION | Fund · AI company  its own trading system nothing to inst | **Compute Desk lets any broker offer GPU compute futures to institutional clients tomorrow** |
| 0:15–0:20 | TANTALUM | evidence/2026-12-05T05-14-55-317Z.png | **Built today by Tantalum, our own agent runtime. Not a wrapper around someone else's agent.** |
| 0:20–0:26 | THE FACTORY | Router agent  reads the issue · never writes code · event- | **One router agent hands each SDLC stage to a subagent** |
| 0:26–0:29 | 1 SPEC · subagent | evidence/sub-t8-0-end.png | **Spec and design: written by subagents from the issue** |
| 0:29–0:33 | 3 CODE · 4 QA | evidence/sub-t217-0-top.png, evidence/sub-t521-0-end.png | **Code, then QA against human-written FIX tests: 4/12 → 10/10** |
| 0:33–0:38 | 5 REVIEW | evidence/2026-12-05T05-56-53-734Z.png | **The reviewer agent caught a real FIX injection. Fixed and re-tested.** |
| 0:38–0:41 | 8 REQUIREMENT CHANGE | # Maintenance: list B300 and the Osaka region, # | **Then the requirements changed: add B300 and Osaka, delist MI300X** |
| 0:41–0:45 | 8 MAINTAIN · subagent | evidence/sub-t800-0-end.png | **Impact, plan, code, 22/22 unit tests, regression, review, release: under 10 minutes** |
| 0:45–0:49 | PARALLEL | evidence/2026-12-05T06-40-04-287Z.png | **Two more features at once, each subagent in its own git worktree** |
| 0:49–0:52 | REQUIREMENT FROM A USER | 16:51  teammate, looking at the desk:        "I just want t | **A real user asked for a change at 16:51. Coded and tested by 17:06.** |
| 0:52–0:56 | FACTORY REPORT | run/factory-report.png | **Read from the journal: 35 subagent runs, 1,139 model calls, 15 human messages** |
| 0:56–1:02 | THE PRODUCT · broker desk on :8282 | run/video/desk/004.png | **A fund sends orders over FIX. Good ones fill. One over the $250,000 limit is refused.** |
| 1:02–1:07 | THE PRODUCT | run/video/desk/010.png | **B300 in Osaka trades now: the rule change the factory shipped this afternoon** |
| 1:07–1:13 | THE PRODUCT | run/video/desk/028.png | **Bad contracts never reach the exchange. The desk tells the fund exactly why.** |
| 1:13–1:20 | BROKER DESK VIEW · FIX message stream | run/video/desk6/qa-detail.png | **Every FIX message in and out, newest first. Click one to see every tag.** |
| 1:20–1:25 | READY TO SHIP | docs/deployments.md   (written by the deploy agent) 2026-12 | **Deployed, smoke-tested and health-checked by the factory** |
| 1:25–1:30 | card | Compute Desk  built by Tantalum · replayable · runs on your | **Compute Desk · github.com/intelac/compute-desk** |

## The pitch (say this in the live demo, about 25 seconds)

GPU compute is becoming a commodity. CME and ICE have announced compute futures. But to trade them, every broker needs pre-trade risk rules for GPU contracts: which chips, which regions, when a chip is retired. And those rules change every few months.

Compute Desk is a pre-trade risk gateway that brokers plug into their existing FIX system. A fund sends an order as usual. Compute Desk checks it and passes only compliant orders to the exchange.

The real product is the factory behind it. When the exchange changes a rule, Tantalum turns that change into tested, reviewed, auditable code. Today it took under ten minutes.

Who pays: the broker. Who orders: the broker's clients, funds and AI companies.

## Spoken script for the video (Yi), about 215 words

**[0:00]** CME and ICE have announced GPU compute futures: Wall Street wants to trade compute. But funds move money through FIX, and most GPU capacity is still bought on web consoles.

**[0:10]** Compute Desk fixes that: a fund sends a GPU-hour forward from its existing trading system, and the desk runs pre-trade risk checks and routes it to an existing compute marketplace. Brokers run it; clients connect with nothing to install. It lets any broker offer GPU compute to institutions tomorrow. We didn't write it. Tantalum, our own agent runtime, did.

**[0:20]** One router agent takes an issue and hands each stage to a subagent: spec, design, code, then QA against FIX tests that people wrote first. Four of twelve passing became ten of ten.

**[0:34]** The reviewer agent found a real security bug: the rejection message echoed the fund's own input, so a crafted order could forge fields. Fixed, and tested again.

**[0:40]** Then the requirements changed: list B300 GPUs and Osaka, delist MI300X. The factory planned it, coded it, ran regression and shipped it in under ten minutes, and built two more features in parallel. And at 16:51 my teammate looked at the desk and asked to see every FIX message. The factory coded it, tested it and reviewed it, on its own. Every step is in a journal you can replay.

**[0:55]** Here's the product. A fund places orders. Good contracts fill. Bad ones are refused, and the desk tells the fund exactly why.

**[1:20]** Deployed, tested and health-checked by the factory. Compute Desk.

## Still to do

- Swap the FIX message stream shot for the released build once issue #6 ships, and put the measured feedback-to-release minutes on the user-requirement card.
- Yi records the voice-over; `video/assemble.swift` can lay it under the frames.
