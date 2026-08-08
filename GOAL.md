# Full Repository Scan Goal

```mermaid
flowchart TD
  A["Explicit C4 scan request"] --> B["Get or create matching Codex Goal"]
  B --> C["Load or initialize scan state"]
  C --> D["Register C4 memory in repository AGENTS.md"]
  D --> E["Choose next concrete task"]
  E -->|Task exists| F["Analyst writes staged analysis"]
  F --> G["Reviewer validates evidence and patch"]
  G -->|Rejected| F
  G -->|Approved| H["Commit canonical state"]
  H --> E
  E -->|No task| I["Validate file and knowledge frontiers"]
  I -->|Gap found| J["Append specific follow-up task"]
  J --> E
  I -->|Clean| K["Verify project memory registration"]
  K --> L["Mark built-in Goal complete"]
```

# Goal objective

Create or reuse a built-in Codex Goal with this concrete objective, resolving both paths:

> Fully scan the currently active branch of `<repository-root>` at its captured commit into an evidence-backed C4 ontological index at `<state-root>`; cover every included repository file, resolve the knowledge frontier, validate all canonical state, record the active branch name and full commit SHA, and register the index as persistent project memory in `<repository-root>/AGENTS.md`.

Do not set a token budget unless the user explicitly supplies one.

# Goal initialization

1. Call `get_goal` before starting or resuming work.
2. If an unfinished Goal already names the same repository and objective, reuse it.
3. If there is no unfinished Goal, call `create_goal` with the resolved objective above.
4. If another unfinished Goal is active, stop without mutating that Goal. Do not replace it or mark it complete/blocked to make room.
5. Resolve the repository root and state root.
6. Detect the scan mode:
   1. `fresh`: no usable prior state
   2. `resume`: usable incomplete state exists
   3. `refresh`: a complete or partial index exists and repository contents changed
   4. `diff`: base/target refs are supplied; use diffs as an optimization while preserving full-index completion criteria
7. Capture the active checkout identity before inventory for every scan:
   1. `active_branch = git branch --show-current`
   2. `active_commit_sha = git rev-parse HEAD`
   3. when the checkout is detached, set `active_branch` to `detached@<active_commit_sha>`
   4. persist both values in the inventory repository record, `understanding.json.repository`, and `run-report.md`
   5. in `diff` mode, if `target_ref` is supplied, require `resolved_target_sha == active_commit_sha`; otherwise stop before scanning rather than indexing a different ref
8. Do not stop for a separate planning confirmation. Initialize missing state and continue the same Goal.

# Canonical state

Use the state root as the durable scan checkpoint. Ensure these exist and remain synchronized:

1. `file-inventory.json`
2. `scan-status.json`
3. `scan-plan.json`
4. `hypotheses.json`
5. `understanding.json`
6. `evidence-ledger.json`
7. `goal-audit.json`
8. `run-report.md`
9. `staging/`

Treat `understanding.json` as the compact ontological index and `evidence-ledger.json` as its audit trail. Do not embed the raw ledger into the index.

# State initialization and refresh

1. Load valid existing state before creating or changing anything.
2. Initialize missing canonical files from the current `2.0` templates in `assets/templates/`; never overwrite valid existing state merely because a template exists.
3. Before dispatching work, migrate every legacy `1.x` state file using the migration contract in [references/STATE_MODEL.md](references/STATE_MODEL.md). Record the migration in `run-report.md` and `scan-status.json.history`.
4. Preserve canonical knowledge, historical evidence, resolved/open hypotheses, completed tasks, and blocker-audit observations subject to that conservative migration.
   1. After every successful `create_goal`, generate and store a new UUID in `goal-audit.json.goal_epoch`, even when the new Goal has the same objective as an older Goal.
   2. Store a SHA-256 of the resolved built-in Goal objective in `goal-audit.json.goal_objective_sha256`.
   3. Reset the active blocker fingerprint/count whenever a new Goal is created, the objective hash changes, or a blocked Goal is resumed. Do not carry a blocker streak between Goal instances.
5. Normalize legacy evidence storage:
   1. copy `understanding.json.evidence_index` entries into `evidence-ledger.json`
   2. preserve `scan-status.json.files[*].evidence_refs`
   3. remove the embedded index after the copy succeeds
   4. during a `1.x -> 2.0` migration, retire those legacy entries and clear current evidence refs until files are re-reviewed under the `2.0` contract
9. Build or refresh `file-inventory.json` from the repository tree:
   1. use `rg --files`, `git ls-files`, or an equivalent source-oriented listing first
   2. record include/exclude decisions and reasons for every tracked path
   3. represent heavyweight generated, vendored, cache, or artifact trees with compact excluded-subtree sentinels instead of enumerating thousands of irrelevant files
   4. explicitly include meaningful source files inside otherwise excluded subtrees
   5. unconditionally exclude the exact state-root contents when the state root is inside the repository; record at most one stable `scan_state` subtree sentinel, and never place state files on either scan frontier or in the source snapshot payload
   6. compute `content_sha256` for every included regular file and a deterministic fingerprint for every included symlink
   7. resolve supplied git refs to immutable commit SHAs
   8. compute the repository snapshot digest with `scripts/snapshot_digest.py` as defined in [references/STATE_MODEL.md](references/STATE_MODEL.md)
10. Build or refresh `scan-status.json` from inventory and prior approved state.
11. Preserve `full` status only when `approved_content_sha256` equals the current inventory hash. Mark changed/new paths for rescan and deleted paths as removed. Conservatively rescan legacy `full` files that lacked a reviewed hash.
12. Build or refresh the internal `scan-plan.json` in strict C4 order:
   1. Context
   2. Container
   3. Component
   4. Code
13. Apply [references/PROJECT_MEMORY_INTEGRATION.md](references/PROJECT_MEMORY_INTEGRATION.md) as soon as `understanding.json` exists.

# Internal task planning

1. Track two frontiers throughout the Goal:
   1. file frontier: included files not yet review-approved as `full`
   2. knowledge frontier: open hypotheses, missing relationships, or materially empty C4/supporting views implied by repository evidence
2. Make every task concrete and dispatchable. Never create a generic task such as "scan remaining files".
3. Give each task at least:
   1. stable `id`
   2. short `title`
   3. `c4_level`
   4. `frontier_kind`
   5. `goal`
   6. `scope`
   7. `acceptance_criteria`
   8. `selection_mode`
   9. ordered `candidate_files`
   10. dependencies and `status`
4. Use `bulk` mode for semantically flat families such as migrations, fixtures, generated route registries, or repetitive configuration. Keep candidate lists comprehensive and process comfortable batches per cycle.
5. Use `explicit` mode for a semantically specific component or question.
6. Keep `scan-plan.json` self-contained enough to resume without conversational context.

# Orchestrator responsibilities

1. Coordinate the scan; do not treat private orchestration reasoning as repository evidence.
2. Never mutate `understanding.json`, `hypotheses.json`, canonical `scan-status.json`, or evidence state from unreviewed analysis.
3. Put candidate work in `staging/` first.
4. Execute one internal task at a time.
5. Keep advancing within the active Goal until the finish gate passes or a genuine blocker prevents progress.
6. Do not mark the Goal complete at checkpoints or intermediate milestones.
7. Self-heal malformed staged JSON, unsafe patch paths, stale evidence pointers, and other routine orchestration defects by revising the same task.

# Persistent Analyst and Reviewer

1. Use one Analyst and one Reviewer at a time.
2. Reuse an existing matching live agent from an earlier Goal turn when available; otherwise spawn each role once for the current run and reuse it across tasks.
3. Analyst role:
   1. inspect the dispatched repository scope
   2. write `staging/<task-id>.analysis.json`
   3. never mutate canonical state
4. Reviewer role:
   1. validate claims, evidence, coverage, and patch safety
   2. write `staging/<task-id>.review.json`
   3. approve or reject; never mutate canonical state
5. Wait for an agent to finish rather than polling or pinging for status.

# Dispatch envelope

Every Analyst dispatch must contain these labeled fields:

1. `TASK_JSON=<single task object copied from scan-plan.json>`
2. `ABSOLUTE_CANDIDATE_FILES=[...]`
3. `MODE_CONTEXT=<single JSON object>`; include the normalized `active_branch` and `active_commit_sha`, and in `diff` mode the resolved target SHA
4. `STATE_SNIPPETS=<single JSON object or []>`
5. `STAGING_TARGET=<absolute path to staging/<task-id>.analysis.json>`

Every Reviewer dispatch must contain:

1. `TASK_JSON=<single task object copied from scan-plan.json>`
2. `STAGED_ANALYSIS_PATH=<absolute path>`
3. `REQUIRED_REVIEW_CONTEXT=[...]`
4. `REVIEW_TARGET=<absolute path to staging/<task-id>.review.json>`

Require agents to write their artifact and return only a short completion/blocker note. Load [references/OUTPUT_CONTRACT.md](references/OUTPUT_CONTRACT.md) for exact staging shapes.

# Execution loop

For each ready internal task:

1. Verify dependencies and C4 order.
2. Set the task and selected file records to `in_progress` without changing approved architecture knowledge.
3. Dispatch exactly one task to the Analyst.
4. Verify the staged analysis exists, parses, matches the task, and uses safe RFC 6902 paths rooted at `understanding.json`.
5. Verify evidence `supports_paths` resolve to the intended post-apply nodes.
6. Send routine staging defects back to the same Analyst until corrected.
7. Dispatch valid staged work to the Reviewer with enough source/diff context to verify it.
8. On rejection:
   1. keep canonical state unchanged
   2. pass concrete feedback to the same Analyst
   3. repeat the task
9. On approval, re-run commit-safety checks against current canonical state.
10. If safe, commit in this order:
    1. apply `understanding_patch` to `understanding.json`
    2. resolve/remove old hypotheses and append new open hypotheses
    3. mark the task done and clear `active_task_id`
    4. update file statuses only for the approved scope and set `approved_content_sha256` to the reviewed inventory hash
    5. apply reviewer-approved `evidence_transitions` to old ledger entries, then add new evidence as `active`
    6. replace changed-file `evidence_refs` with current active evidence; retain historical ledger entries for audit without treating them as current support
    7. append the cycle to `run-report.md`
11. Select the next task without asking for an intermediate user confirmation.

# Frontier closure

1. A closed file frontier is insufficient when meaningful knowledge gaps remain.
2. If included files are `full` but hypotheses or architecture gaps remain, append specific knowledge tasks and continue.
3. Knowledge tasks may reuse `full` files as evidence without downgrading file status.
4. When new evidence supports existing index nodes, add evidence references without duplicating architecture entries.
5. In diff mode, follow [references/DIFF_MODE.md](references/DIFF_MODE.md), but validate that unchanged approved state plus refreshed changed paths still forms a complete current index.

# Blockers and Goal continuation

1. Treat repository ambiguity, inability to read required files, irrecoverably inconsistent canonical state, or an environment failure with no safe route around it as hard blockers.
2. Do not treat difficult work, a large frontier, a routine staging defect, nearing a token budget, or an intermediate checkpoint as a blocker.
3. Persist blocker audit only in `goal-audit.json`:
   1. derive a stable fingerprint from blocker type, affected path/tool, and normalized cause
   2. on the first observation, store the fingerprint with `consecutive_goal_turns = 1`
   3. increment only once per later Goal turn when the same blocker persists and no meaningful progress occurred
   4. reset the fingerprint and count after meaningful progress or a different blocker
   5. attach every observation to the current `goal_epoch` and append timestamped evidence without copying built-in Goal status into this file
4. Preserve state and keep the built-in Goal active on the first and second consecutive Goal turns with the same blocker.
5. Call `update_goal(status="blocked")` only when `goal-audit.json` proves that same blocker persisted for at least three consecutive Goal turns and no meaningful progress is possible.
6. If a blocked Goal is resumed, reset the blocker audit and begin a fresh three-turn count.
7. If the user asks to stop before completion, preserve the checkpoint and leave Goal status under user control; do not falsely mark it complete or blocked.

# Final source reconciliation

1. Re-capture the normalized active checkout identity (`git branch --show-current` plus `git rev-parse HEAD`; use `detached@<sha>` when the branch command is empty) and compare it with the accepted `active_branch` and `active_commit_sha` in both canonical repository metadata locations. If it changed, update the inventory, `understanding.json`, and `run-report.md`, invalidate the accepted snapshot, and resume the task loop against the new active checkout; do not enter the finish gate.
2. In `diff` mode, require the resolved `target_ref` SHA to equal the current active commit SHA before continuing.
3. Immediately before the finish gate, rebuild the source-oriented inventory from the current working tree.
4. Exclude the exact state root again, then recompute all included content fingerprints, resolved ref SHAs, and the canonical snapshot digest with `scripts/snapshot_digest.py`.
5. Compare the fresh snapshot with the inventory whose hashes were review-approved:
   1. add new paths to inventory/status and queue concrete tasks
   2. mark changed or renamed paths for rescan
   3. mark deleted paths removed and queue stale-knowledge cleanup
   4. revisit the knowledge frontier when drift changes component relationships even if some files are unchanged
6. If any drift exists, do not enter the finish gate. Resume the task loop and repeat reconciliation after the new work is approved.
7. Continue only when a fresh snapshot matches all `full` records by hash and path from the same capture and the active branch/commit identity is unchanged from that accepted capture.
8. Store the accepted snapshot digest in both `file-inventory.json.snapshot.digest` and `understanding.json.repository.source_snapshot_digest`.

# Finish gate

Before completing the built-in Goal:

1. Run [references/VALIDATION.md](references/VALIDATION.md).
2. Confirm final source reconciliation found no drift and every included file is `full` with `approved_content_sha256` equal to its current inventory hash; excluded/ignored/removed records have explicit reasons.
3. Confirm `hypotheses.json.items` is empty and no material knowledge gap remains.
4. Confirm every staged analysis has a review decision and no rejected work reached canonical state.
5. Confirm no internal task remains `todo`, `in_progress`, or `blocked`, and `active_task_id` is `null`.
6. Confirm `understanding.json` is readable as a full C4 ontological index and every material claim can be traced through `evidence-ledger.json` to source.
7. Re-open the repository-root `AGENTS.md` and verify the current project-memory rule according to [references/PROJECT_MEMORY_INTEGRATION.md](references/PROJECT_MEMORY_INTEGRATION.md).
8. Confirm `goal-audit.json` has no active blocker fingerprint or positive consecutive count.
9. Append the final validation result and accepted source snapshot digest to `run-report.md`.
10. Only then call `update_goal(status="complete")`.
11. If the Goal has an explicit token budget, report final token usage from the completion result to the user.
