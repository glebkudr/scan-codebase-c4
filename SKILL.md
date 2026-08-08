---
name: scan-codebase-c4
description: "[Run only when the user explicitly asks] Fully scan or refresh a repository as a persistent, evidence-backed C4 ontological index that compresses architecture context and supports later retrieval of where and how code works. Run the scan through Codex's built-in Goal mechanism, resume from JSON state, use an analyst/reviewer loop, and register the index in project rules for future threads."
---

# Scan Codebase C4

Turn a repository into a compact, evidence-backed ontological index: a durable map of system purpose, containers, components, responsibilities, interfaces, data, and important code paths. Use the result to compress repository context and retrieve the source locations that explain how a part of the system works.

# Goal-driven contract

1. Use Codex's built-in Goal mechanism as the lifecycle owner for the entire scan.
2. Treat the goal as complete only when the repository is fully indexed, both scan frontiers are closed, validation passes, and project-memory registration is current.
3. Keep `scan-plan.json` only as the internal, resumable task queue. Do not expose planning and execution as separate user stages or wait for an intermediate confirmation.
4. Open [GOAL.md](GOAL.md) and follow it from initialization through completion or a genuine blocker.

# Manual invocation rules

1. Use this skill only when the user explicitly asks to scan, index, refresh, or resume a repository with this skill.
2. Require an explicit repository-root path or state-root path. If the path is missing or ambiguous, ask instead of guessing.
3. Do not require an intent keyword beyond the explicit request to use the skill.
4. A diff or ref range changes discovery strategy, not the completion criterion: the final index must still describe the full current repository.

# Built-in Goal rules

1. Call `get_goal` at the start.
2. Reuse an unfinished goal when it already targets the same repository and C4 index.
3. If no matching unfinished goal exists, call `create_goal` with the concrete objective defined in [GOAL.md](GOAL.md). Do not set `token_budget` unless the user explicitly requested one.
4. If a different unfinished goal is active, do not replace, complete, or block it. Report that conflict and request direction because Codex supports only one unfinished goal at a time.
5. Never mark the goal complete for a saved checkpoint, a closed file frontier with open knowledge gaps, or a user-accepted partial scan.
6. Call `update_goal(status="complete")` only after the finish gate passes.
7. Call `update_goal(status="blocked")` only when the same hard blocker has persisted for at least three consecutive goal turns and no meaningful progress is possible. After a blocked goal is resumed, restart that three-turn audit.
8. Do not emulate Goal status with prose or a custom status field. The built-in Goal is authoritative; state-root files are durable scan checkpoints, and `goal-audit.json` stores only the blocker fingerprint/streak needed to enforce the three-turn blocked threshold.

# Persistent project-memory registration

1. After resolving the repository/state roots and ensuring `understanding.json` exists, open and follow [references/PROJECT_MEMORY_INTEGRATION.md](references/PROJECT_MEMORY_INTEGRATION.md).
2. Register the C4 index in the repository-root `AGENTS.md` before completing the Goal.
3. Keep skill invocation manual: future threads consult an existing index automatically because of the project rule, but they must not run or refresh this skill unless the user explicitly asks.

# Default state root

Unless the user specifies otherwise, use `.codex/c4-scan/` under the repository root.

# Selected checkout identity

Run a normal scan against the repository's currently checked-out active branch. At
initialization, capture the branch name with `git branch --show-current` and the
full 40-character commit SHA with `git rev-parse HEAD`. Persist both values in the
canonical inventory, `understanding.json`, and `run-report.md` so the index states
exactly which branch and commit it describes. If the checkout is detached, record
the explicit identity `detached@<full-commit-sha>` as the branch value. Final source
reconciliation must verify that the active branch and commit still match the
captured identity; if they changed, refresh the snapshot and continue the scan
against the new active checkout.

Apply the same identity rule in `diff` mode: the active checkout remains the source
of the final index, and a supplied `target_ref` must resolve to the captured active
commit. If it resolves elsewhere, stop before scanning and require the target
checkout to be selected explicitly; do not silently index a different ref.

# Context hygiene

1. Load [GOAL.md](GOAL.md) for the execution lifecycle.
2. Load [references/PROJECT_MEMORY_INTEGRATION.md](references/PROJECT_MEMORY_INTEGRATION.md) when initializing or validating project-memory registration.
3. Load other references only when needed:
   1. [references/STATE_MODEL.md](references/STATE_MODEL.md) for state fields and statuses
   2. [references/OUTPUT_CONTRACT.md](references/OUTPUT_CONTRACT.md) for staging artifacts
   3. [references/VALIDATION.md](references/VALIDATION.md) for finish criteria
   4. [references/DIFF_MODE.md](references/DIFF_MODE.md) for diff semantics
4. Keep user-facing output focused on Goal status, completed deliverables, blockers, and the next automatic continuation. Do not paste large state blobs unless asked.

# Design note

The built-in Goal owns persistence and continuation. The state root owns auditable repository knowledge. The internal task queue and analyst/reviewer loop make each canonical index mutation evidence-backed and resumable.
