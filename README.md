# Compute Desk

**Turn GPU compute into something Wall Street can order directly.**
Built end to end by an auditable AI software factory, at c0mpiled-15 SanFransokyo #3, Tokyo, 2026-12-05.

**Demo video (90 s):** [video/compute-desk-demo.mp4](video/compute-desk-demo.mp4)

> GPU compute is becoming a commodity. CME and ICE have announced compute futures. But to trade them, every broker needs pre-trade risk rules for GPU contracts: which chips, which regions, when a chip is retired. And those rules change every few months.
>
> Compute Desk is a pre-trade risk gateway that brokers plug into their existing FIX system. A fund sends an order as usual. Compute Desk checks it and passes only compliant orders to the exchange.
>
> The real product is the factory behind it. When the exchange changes a rule, Tantalum turns that change into tested, reviewed, auditable code. Today it took under ten minutes.

- **YC RFS:** Financial Services for Physical Infrastructure: GPU capacity as a tradable, hedgeable asset.
- **Also:** AI for Air-Gapped Environments. The factory runs on a machine you own, every agent step is journaled and replayable, and the model route is a config line.

## Why this product

Wall Street has started treating compute as a commodity: in 2026 CME Group and Silicon Data [announced H100 and B200 rental-index futures](https://www.cmegroup.com/media-room/press-releases/2026/5/12/cme_group_and_silicondatapartnertolaunchfirstcomputefutures.html), and ICE [announced compute futures with Ornn](https://ir.theice.com/press/news-details/2026/ICE-and-Ornn-to-Launch-GPU-Compute-Futures-Contracts/default.aspx). But most GPU capacity is still bought on web consoles from clouds and data centers that have no way into an institution's trading stack. Institutional money moves through FIX, the protocol every bank, hedge fund and broker trading system already speaks. Compute Desk is the bridge: a fund sends a GPU-hour forward from its existing order system, for example

```
GPU-H100-TYO-2027Q1   buy 8,000 GPU-hours @ 2.15 USD per GPU-hour
```

and the desk checks it before it reaches the venue: listed model, delivery region, delivery quarter, whole 8-GPU node-hours, price band, and a 250,000 USD per-order limit. A good order is routed to the GPU venue and its fill comes back the same way. A bad one is refused with a reason the fund can read.

Compute Desk is a broker gateway with pre-trade risk, not an exchange: matching stays with the existing GPU compute marketplaces, and in the demo a simulated venue fills the orders. It is the pipe that brings institutional money into compute markets that already exist.

### Where Compute Desk sits

```
 Fund / AI company / data center            Compute Desk                     Where the trade happens
 (its own order management system)   (gateway run by the broker)
 ───────────────────────────────── FIX ─▶ contract checks          ─ FIX ─▶  CME / ICE compute futures (announced; cash-settled)
                                          pre-trade risk limits              or an existing GPU rental marketplace
          ◀──────────── fills and rejections, with the reason, back the same way ────────────
```

Exchanges match orders; checking an order before it reaches the market is the broker's job, and regulators require it (for example SEC Rule 15c3-5 and CFTC Rule 1.73). GPU contracts bring rules no generic gateway knows: which GPU models and delivery regions are listed, delivery quarters, node-hour lot sizes, delistings. Compute Desk is that layer. When the listing changes (stage 8 today: add B300 and Osaka, delist MI300X after 2027Q2), the rules change with it. Compute Desk does not match, clear or settle.

**Who uses it:** the broker (for futures, the FCM) runs and pays for Compute Desk. Its clients, funds and AI companies, send orders from the trading systems they already have, over FIX, with nothing to install. NEXUM is a sell-side FIX engine, the broker's side of the connection. In one line: *Compute Desk lets any broker offer GPU compute futures to institutional clients tomorrow.*

The desk is a set of plugins on [NEXUM](https://github.com/intelac/nexum-fix), a FIX order-routing engine.

## Why Tantalum is different

The factory is not a wrapper around someone else's coding agent. [Tantalum](https://github.com/intelac/tantalum) is our own agent runtime, and each point below happened today, on screen:

| | What it means | Shown today |
|---|---|---|
| **Superagent and subagents** | A router agent fans work out to subagents and joins their results; each subagent has its own session you can open. | 35 subagent runs under one router; two features specced, coded and reviewed at the same time in separate git worktrees. On a teammate's laptop, the same factory ran four specialist subagents in parallel for design and four for build, and took a new requirement mid-build without stopping any of them |
| **Event-driven core** | Nothing polls. A user message, a task result or an outside message is an event that starts an agent turn; a finished subagent is an event that wakes the router. | The router idles while subagents work and resumes the moment a result lands |
| **Journal: auditable, replayable** | Every model call, tool call, command and approval is a line in an append-only journal. Any turn can be replayed against the record. | 2,768 journal records today (by 17:21), read straight from the journal for the factory report |
| **Trajectory view** | Every turn of every session laid out as a timeline: model calls, tool calls, timings, tokens. | The router's Trajectory tab and each subagent's session page |
| **Supervised by rules and a watchdog** | After every turn the platform checks fact rules (failed run, repeated approvals, ...) and records findings; the watchdog plugin (optional, off today) reads them and logs what a maintainer should look at. A stream watchdog cuts off a model that stops sending. | Findings recorded today: the gpt-5.5 HTTP 400 run failure, and 15 one-off approvals in an hour, which is what led us to switch approval mode |
| **Model-agnostic** | A skill names its model in one line. Routes are OpenAI-compatible endpoints, hosted or local. | Mid-run switch from GLM-5.3 to gpt-5.5 to gpt-6.2-astra, factory kept going |
| **Skills are agents** | Each SDLC stage is a SKILL.md file: swap one, the rest still work. | Eight skills, one per stage, in `factory/skills/` |
| **Enterprise controls** | Command approval, allowed-directory list, admin-locked policies, a person at the merge. | Approval cards, the workspace allow-list stopping an out-of-scope folder |
| **Reviews that catch real bugs** | A read-only reviewer agent with a security brief. | Found and got fixed a FIX field-injection bug before release |

## The factory

Tantalum is an event-driven agent runtime. One **router agent** (the superagent) never writes code. It reads an issue, hands each SDLC stage to a **subagent** running a stage skill, reads the result, and decides the next step. Every model call, tool call and decision is a line in an append-only journal that can be replayed.

```
docs/issues/NN-*.md  (written by a person)
        |
   router agent (gpt-6.2-astra)
        |-- 1 Spec         desk-spec        -> docs/specs/<feature>.md
        |-- 2 Design       desk-architect   -> docs/design/<feature>.md
        |-- 3 Code         desk-coder       -> Java + unit tests on a feature branch
        |-- 4 QA           desk-qa          -> build, restart desk, FIX conformance from both sides
        |-- 5 Review       desk-reviewer    -> read-only code + security review, APPROVE / REQUEST CHANGES
        |       (REQUEST CHANGES -> one desk-coder fix round -> desk-qa again)
        |-- 6 Deploy       desk-deploy      -> merge, build, restart, smoke test, docs/deployments.md
        |-- 7 Operations   desk-ops         -> health report, docs/ops/health.md
        '-- 8 Maintenance  desk-maintainer  -> change a released feature from an issue, then QA + review
```

The eight skills are in [`factory/skills/`](factory/skills). The router prompt is [`factory/kickoff-issue-01.md`](factory/kickoff-issue-01.md).

### Parallel subagents

For two independent features (issue #2, notional limit, and issue #4, trading desk page) the router ran the stages as waves: two spec agents at once, then two coders at once, then two reviewers at once, each in its own git worktree. QA ran one feature at a time, because the desk is one running process.

### What happened today

| Stage | Issue #1 contract gate | Result |
|---|---|---|
| 1 Spec | `docs/specs/contract-gate.md` (29e737a) | 10 rules, tied to the 10 conformance checks |
| 2 Design | `docs/design/contract-gate.md` | gate plugin on the fund's inbound FIX session |
| 3 Code | `ContractValidator`, `ContractGatePlugin`, tests (9c77579) | |
| 4 QA | `qa/desk_conformance.py contract` | 4/12 before, **10/10 contract checks** after |
| 5 Review | REQUEST CHANGES | **found a real FIX injection**: the rejection text echoed the fund's own symbol unescaped, so a crafted symbol could forge fields in the desk's reply. Fixed in bc6fa09 (`Text58Safe`), QA re-run 10/10 |
| 6 Deploy | 0f057b6, 02c755f | smoke test 10/10, both FIX sessions logged on |
| 7 Ops | `docs/ops/health.md` (988c401) | also flagged orders the venue never acknowledged |
| 8 Maintenance | issue #3, a7c94ee | B300 and Osaka listed, MI300X delisted after 2027Q2; reviewer APPROVE and noted a QA fixture that will expire in April 2027 |

| Parallel round | Issue | Result |
|---|---|---|
| Feature A | #2 per-order notional limit (250,000 USD) | live FIX QA **12/12**, reviewer APPROVE, merged e892cfb |
| Feature B | #4 trading desk page on :8282 | headed Playwright QA **5/5** on screen (2 fills, 3 rejections with the right reasons); merged 746ba1c, released 64662f4 with **12/12** FIX checks |
| Requirement from a user | #6 FIX message stream on :8282 | live at 18:09 (9fd9dc9), 12/12 FIX checks, one tracked follow-up (#7) |

### Requirement changes

Two changes went through the factory today, the way they would in a real desk:

1. **The exchange changes a rule** (issue #3, stage 8): list B300 and Osaka, delist MI300X after 2027Q2. From the issue to release: about 9.5 minutes in the journal (15:10:53 to 15:20:16 JST), reviewer APPROVE, all checks still green.
2. **A user asks for something** (issue #6): at 16:51 JST, looking at the trading desk, our teammate asked *"I can't see the details of each order"* and then narrowed it to *"I just want to see every FIX event, message by message"*. That became issue #6: a FIX message stream on the desk page, newest first, one row per message in or out, click a row for every tag=value, plus role labels (*Client (simulated fund FUNDX)* on the ticket, *Broker desk view* over the blotter and the stream). The router handed it to a coder subagent at 16:56. Code was committed at 17:03 and passed headed QA at 17:06 (5/5 tickets, 2/2 message inspections, 12/12 FIX checks). The reviewer asked for two fixes at 17:13 and the person added two layout notes; after the fix round QA passed again at 17:36, and the reviewer flagged one remaining edge case (a lost row selection when two identical messages repeat). At 18:07 the person at the merge gate shipped it with that case tracked in [`docs/issues/07-inspector-selection-followup.md`](docs/issues/07-inspector-selection-followup.md). Live at 18:09 (9fd9dc9), 12/12 FIX checks: **78 minutes from the request to production, 25 of them waiting for that human decision.**

### Shipping with known issues

The re-review of the trading desk asked for changes on two edge cases: a fund reusing a ClOrdID across a gap in the FIX traffic could attach a rejection to the older row, and `scripts/desk stop` could misreport if the timezone changes between start and stop. Neither touches the orders sent to the venue. A fix round would have cost 15 to 20 minutes, so the person at the merge gate shipped with both written down in [`docs/issues/05-desk-ui-followups.md`](docs/issues/05-desk-ui-followups.md).

### Who checks the work

1. **Acceptance tests written by people before the agents start.** [`qa/desk_conformance.py`](qa/desk_conformance.py) drives the desk over real FIX: fixprobe plays the fund on one side and the GPU venue on the other, and the test checks the messages that actually crossed the wire. Agents may read it, never edit it.
2. **A reviewer agent** with a read-only brief: bypasses, silent drops, injection.
3. **A person** at the merge.

### Models

Stages 1 and 2 started on GLM-5.3-flash. Coding stalled there, so the coder moved to gpt-5.5, and from stage 6 on the router and all eight skills ran on **gpt-6.2-astra**. Each skill names its model in one line (`model: gpt6/gpt-6.2-astra`). Swapping in a local model for an air-gapped site is the same one-line change.

## What a person did, and what the agents did

To be exact about it:

- **People wrote:** the issues in `docs/issues/`, the acceptance test `qa/desk_conformance.py`, `config/desk.yaml`, `scripts/desk`, the eight skill files, and the router prompts.
- **Outside Tantalum, by hand:** the first merge of `feature/contract-gate` (the human review gate); the decision to merge the trading desk with two known issues; `factory/responses_adapter.py`, a small proxy that lets Tantalum call gpt-6.x, which only supports tools on OpenAI's Responses API; a patch to Tantalum's OpenAI client (`max_completion_tokens`); the screenshot recorder in `video/` (screenshot recorder, factory report, video frames).
- **The agents wrote:** everything in `product/`, `desk-ui/`, `qa/desk_ui_demo.mjs`, `docs/specs/`, `docs/design/`, `docs/ops/`, `docs/deployments.md`, and the later merges.

## What existed before today

| Before today | Built today |
|---|---|
| Tantalum runtime (journal, tasks, skills, local tools) | the factory: eight skills, router prompts, model routing |
| NEXUM engine and fixprobe | `config/`, `scripts/desk`, `qa/` (by people) |
| | `product/`, `desk-ui/`, all specs, designs and reports (by agents) |

## Run it

```sh
(cd ~/projects/nexum-fix && mvn -q install -DskipTests)   # the engine, into ~/.m2
(cd product && mvn -q package)
scripts/desk start              # probe as venue, desk, probe as fund
python3 qa/desk_conformance.py  # FIX conformance from both sides
```

Ports: trading desk page http://127.0.0.1:8282, fund -> desk 9980, desk -> venue 9981, NEXUM order monitor http://127.0.0.1:8181, desk MCP 18190, probe MCP 18199.
