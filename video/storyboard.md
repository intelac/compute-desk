# Compute Desk: 90-second video storyboard and script

No AI voice. Yi introduces it, live or recorded. Every shot carries a burned-in English subtitle (the line in **bold**), so the video also works silent.

Structure (organizers' suggestion): problem 10 s, solution 10 s, factory 35 s, product 25 s, ready to ship 10 s. The climax is the requirement change (issue #3).

| Time | Part | Shot | Subtitle (on screen) |
|---|---|---|---|
| 0:00–0:05 | Problem | Title card | **Wall Street can't order GPU compute** |
| 0:05–0:10 | Problem | NEXUM order monitor | **Funds trade through FIX. GPU capacity is still bought on web consoles.** |
| 0:10–0:15 | Solution | Diagram: fund → FIX → Compute Desk → GPU venue | **Compute Desk: GPU-hour forwards, checked and routed over FIX** |
| 0:15–0:20 | Solution | Tantalum router session | **Built today by Tantalum, our own agent runtime. Not a wrapper around someone else's agent.** |
| 0:20–0:27 | Factory | Hierarchy: issue → router → 8 stage skills | **One router agent hands each SDLC stage to a subagent** |
| 0:27–0:34 | Factory | Spec / code / QA subagent sessions | **Spec · Design · Code · QA against human-written FIX tests: 4/12 → 10/10** |
| 0:34–0:40 | Factory | Reviewer REQUEST CHANGES | **The reviewer agent caught a real FIX injection. Fixed and re-tested.** |
| 0:40–0:48 | Factory (climax) | Issue #3 text → maintainer session → QA → deploy line | **Requirement change: add B300 and Osaka, delist MI300X. Impact, plan, code, regression, release: under 10 minutes.** |
| 0:48–0:52 | Factory | Two coders running at once | **Two more features in parallel, each subagent in its own worktree** |
| 0:52–0:55 | Factory | Factory report page | **658 model calls, 22 subagent runs, 7 human messages. All journaled.** |
| 0:55–1:20 | Product | Trading desk page, Playwright entering orders | **A fund places orders. Good contracts fill. Bad ones are refused, with the reason.** |
| 1:20–1:25 | Ship | Deployments log + GitHub | **Deployed, smoke-tested, health-checked by the factory** |
| 1:25–1:30 | Ship | End card | **Compute Desk · github.com/intelac/compute-desk** |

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

**[0:40]** Then the requirements changed: list B300 GPUs and Osaka, delist MI300X. The factory planned it, coded it, ran regression and shipped it in under ten minutes, and built two more features in parallel. Every step is in a journal you can replay.

**[0:55]** Here's the product. A fund places orders. Good contracts fill. Bad ones are refused, and the desk tells the fund exactly why.

**[1:20]** Deployed, tested and health-checked by the factory. Compute Desk.

## Still to do

- Product shot (0:55–1:20) after the factory finishes the trading desk page and the Playwright demo.
- Title, diagram and end cards as 1920x1080 stills.
- Assemble with `video/assemble.swift` (stills + subtitles, no audio); add Yi's recording if provided.
