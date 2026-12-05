# Compute Desk: 90-second video storyboard and script

No AI voice. Yi introduces it, live or recorded. Every shot carries a burned-in English subtitle (the line in **bold**), so the video also works silent.

Structure (organizers' suggestion): problem 10 s, solution 10 s, factory 35 s, product 25 s, ready to ship 10 s. The climax is the requirement change (issue #3).

| Time | Part | Shot | Subtitle (on screen) |
|---|---|---|---|
| 0:00–0:03 | card | Compute Desk  GPU compute that Wall Street can order direct | **CME and ICE have announced GPU compute futures. Wall Street wants to trade compute.** |
| 0:03–0:07 | THE PROBLEM | Funds · banks  trade through FIX   ✕   GPU capacity  boug | **But funds trade through FIX, and most GPU capacity is still bought on web consoles.** |
| 0:07–0:11 | THE SOLUTION | Fund · AI company  its own trading system nothing to inst | **Compute Desk lets any broker offer GPU compute futures to institutional clients tomorrow** |
| 0:11–0:13 | TANTALUM | evidence/2026-12-05T05-14-55-317Z.png | **Built by Tantalum: our own AI software factory, not a wrapper around someone else's agent** |
| 0:13–0:53 | HOW TANTALUM WORKS |  | **(animated flow)** |
| 0:53–0:57 | IN OUR PROJECT · MANY SESSIONS, ONE MAIN WINDOW | run/video/team/c-design4.png | **Many sessions in parallel, none lost: you talk to one super agent, it tracks every subagent.** |
| 0:57–1:01 | IN OUR PROJECT · CODE REVIEW | run/video/team/review-sessions.png | **In code review, the super agent opened independent reviewers in parallel: code, FIX, security, risk.** |
| 1:01–1:04 | CODE REVIEW · HOW IT FLOWS | run/video/team/review-structure.png | **Findings go into review reports; an implementation agent fixes them and re-runs the tests.** |
| 1:04–1:12 | HOW TANTALUM WORKS |  | **(animated flow)** |
| 1:12–1:14 | REQUIREMENT FROM A USER | 16:51  teammate, looking at the desk:        "I just want t | **A real user asked for a change at 16:51. Live at 18:09, every step journaled.** |
| 1:14–1:17 | THE PRODUCT · broker desk on :8282 | run/video/desk/004.png | **A fund sends orders over FIX. Good ones fill. One over the $250,000 limit is refused.** |
| 1:17–1:19 | THE PRODUCT | run/video/desk/010.png | **B300 in Osaka trades now: the rule change the factory shipped this afternoon** |
| 1:19–1:21 | CLIENT · BROKER DESK VIEW | run/video/desk6/rel-top-3.png | **Bad contracts never reach the exchange. The desk tells the fund exactly why.** |
| 1:21–1:25 | BROKER DESK VIEW · FIX message stream | run/video/desk6/rel-detail.png | **Every FIX message in and out, newest first. Click one to see every tag.** |
| 1:25–1:27 | READY TO SHIP | docs/deployments.md   (written by the deploy agent) 2026-12 | **Deployed, smoke-tested and health-checked by the factory** |
| 1:27–1:30 | card | Compute Desk  built by Tantalum · replayable · runs on your | **Compute Desk · github.com/intelac/compute-desk** |

## The pitch (say this in the live demo, about 25 seconds)

GPU compute is becoming a commodity. CME and ICE have announced compute futures. But to trade them, every broker needs pre-trade risk rules for GPU contracts: which chips, which regions, when a chip is retired. And those rules change every few months.

Compute Desk is a pre-trade risk gateway that brokers plug into their existing FIX system. A fund sends an order as usual. Compute Desk checks it and passes only compliant orders to the exchange.

The real product is the factory behind it. When the exchange changes a rule, Tantalum turns that change into tested, reviewed, auditable code. Today it took under ten minutes.

Who pays: the broker. Who orders: the broker's clients, funds and AI companies.

## Spoken script for the video (Yi), about 252 words, timed to the current draft

**[0:00]** Compute is becoming a commodity: CME and ICE have announced GPU compute futures. But institutions trade through FIX, and GPUs are still bought on web consoles.

**[0:07]** Compute Desk is the pre-trade risk gateway that lets any broker offer GPU futures tomorrow. Tantalum, our AI software factory, built it.

**[0:13]** A requirement arrives. The router agent opens a session and plans eight stages, each with its own subagents.

**[0:17]** A spec subagent writes ten testable rules, an architect designs, a coder builds, and two more features run in parallel.

**[0:31]** QA runs FIX tests people wrote first: four of twelve became ten of ten.

**[0:36]** A read-only reviewer caught a real injection bug and sent it back.

**[0:41]** A person approved the merge; it went live with twelve of twelve checks, and an ops subagent watches it.

**[0:49]** Then the market changed: MI300X delisted, B300 listed. Live again in under ten minutes.

**[0:53]** Many sessions run in parallel and none get lost: you talk to one super agent, and it tracks every subagent.

**[0:57]** In our code review, it opened independent reviewers at once: code, FIX, security and risk. Their findings go to an implementation agent to fix and re-test.

**[1:04]** Underneath, an event-driven core: events wake agents, idle agents cost nothing, and every turn is journaled and replayable.

**[1:12]** At 16:51 I asked for a new feature; it was live at 18:09.

**[1:14]** Here's the product: good orders fill, bad ones never reach the exchange, and the desk says why.

**[1:25]** Every rule change becomes tested, auditable code, fast. Compute Desk, built by Tantalum.

## Still to do

- Swap the FIX message stream shot for the released build once issue #6 ships, and put the measured feedback-to-release minutes on the user-requirement card.
- Yi records the voice-over; `video/assemble.swift` can lay it under the frames.
