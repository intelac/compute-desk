# Compute Desk

**A FIX trading desk for GPU-hour forwards, built by an auditable AI software factory.**

YC RFS: *Wall Street for the Physical Buildout* — hedging instruments (such as
GPU capacity options) for the data-center buildout. Built at c0mpiled-15
SanFransokyo #3, Tokyo, 2026-12-05.

## The product

Funds trade forward GPU capacity as ordinary FIX 4.4 orders:

```
GPU-H100-TYO-2027Q1   buy 8000 GPU-hours @ 2.15 USD/GPU-hour
```

The desk is a set of plugins on [NEXUM](https://github.com/intelac/nexum-fix), a
FIX order-routing engine. It checks every order against the contract rules
(model, delivery region, quarter, node-hour lots, price band) and the risk limit
before anything reaches the venue, and answers a refused order with a FIX
rejection that says exactly why.

## The factory

[Tantalum](https://github.com/intelac/tantalum) is an event-driven agent
runtime where every step — each model call, tool call and approval — is a line
in an append-only journal that can be replayed and checked byte for byte.

```
feature request (docs/issues)
  -> main window (router)  -- task --> desk-spec      writes docs/specs/<feature>.md
                           -- task --> desk-coder     writes Java + tests on its own git worktree branch
                           -- task --> desk-qa        builds, restarts the desk, runs FIX conformance
                           -- task --> desk-reviewer  read-only review: bypasses, silent drops
  -> merge
every step: journal line -> trace page / replay / `tantalum check`
```

The skills are in `factory/skills/`. QA is not the model grading itself:
`qa/desk_conformance.py` is written by people, and `fixprobe` stands on both
sides of the desk — as the fund and as the GPU venue — and checks the FIX
messages that actually crossed the wire.

## What existed before today, and what was built today

| Before today | Built today |
|---|---|
| Tantalum runtime (journal, tasks, skills, local tools) | factory skills, wiring |
| NEXUM engine and fixprobe | `config/desk.yaml`, `scripts/desk`, `qa/desk_conformance.py` (by people) |
| | `product/` desk plugins (by the factory's agents), `docs/specs/` |

## Run it

```sh
(cd ~/projects/nexum-fix && mvn -q install -DskipTests)   # the engine, into ~/.m2
(cd product && mvn -q package)
scripts/desk start              # probe + venue side + desk + fund side
python3 qa/desk_conformance.py  # FIX conformance from both sides
```

Ports: fund -> desk 9980, desk -> venue 9981, monitor http://127.0.0.1:8181,
desk MCP 18190, probe MCP 18199.
