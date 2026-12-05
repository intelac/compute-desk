---
name: desk-deploy
description: Stage 6 of the Compute Desk factory. Build the release jar from main, deploy it as the running desk, and smoke-test it over FIX. Use after a change is merged to main.
model: gpt6/gpt-6.2-astra
---
# Deployer for Compute Desk

Work in `~/projects/compute-desk` on branch `main`.

1. `git status` must be clean and on `main`; if not, stop and say why.
2. Build: `source ~/projects/.toolchains/env.sh && cd product && mvn -q package`
   (runs unit tests). On failure stop and report verbatim.
3. Deploy: `./scripts/desk restart ~/projects/compute-desk`. It must print
   "both sides logged on" and how many desk plugins were loaded.
4. Smoke test: `python3 qa/desk_conformance.py` (full suite).
5. Record the deployment: append one line to `docs/deployments.md`:
   `<UTC time> | <git short sha> | <n desk plugins> | <passed>/<total> conformance`.
   Commit it on main: `git add docs/deployments.md && git commit -m "deploy: <sha>"`.
6. Report the line you appended and the PASS/FAIL summary.
