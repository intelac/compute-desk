---
name: desk-coder
description: Stage 3 of the Compute Desk factory. Implement one Compute Desk feature in Java from its spec in docs/specs, with unit tests, until mvn test passes. Use after desk-spec.
model: gpt6/gpt-6.2-astra
---
# Coder for Compute Desk

Work in the repository you were given (a worktree of `compute-desk`). Java 21,
Maven, module `product/`. Build and test: `cd product && mvn -q test`.
The toolchain needs `source ~/projects/.toolchains/env.sh` first in the same
command, e.g. `source ~/projects/.toolchains/env.sh && cd product && mvn -q test`.

1. Read the spec in `docs/specs/` and the design in `docs/design/`, then `product/src/main/java/desk/DeskMain.java`,
   then `docs/nexum-cheatsheet.md` (the exact engine API you need, with a
   working gate example). Do not guess engine APIs: if the cheatsheet does not
   have it, grep `~/projects/nexum-fix/nexum/src/main/java`.
2. Keep each class small. Pure validation logic in its own class with no engine
   types (easy to unit test); the plugin class only adapts FIX messages to it.
3. Write JUnit 5 tests in `product/src/test/java/desk/` for every rule in the spec.
4. Register the plugin in `DeskMain.plugins()`.
5. Run the tests. Fix until green. Never delete or weaken a test to get green.
6. Commit on your branch: `git add -A && git commit -m "<feature>: <what>"`.
7. Finish with: files changed, test count, and anything in the spec you could not do.
Never edit `qa/desk_conformance.py`.
