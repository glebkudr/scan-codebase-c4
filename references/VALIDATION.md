# Validation

Run this checklist before declaring the scan complete.

## Structural checks
- `file-inventory.json`, `scan-status.json`, `scan-plan.json`, `hypotheses.json`, `understanding.json`, `evidence-ledger.json`, and `goal-audit.json` are valid JSON.
- every current canonical/staging file declares `schema_version = 2.0`; archived files under `staging/legacy-v1/` are audit-only.
- `run-report.md` names the active repository roots, scan mode, and the last completed cycle.
- every task referenced by `scan-status.json.files[*].task_id` exists in `scan-plan.json`.
- `scan-plan.json.active_task_id` is `null` at finish time.
- no task remains in `todo`, `in_progress`, or `blocked` at finish time.

## Coverage checks
- no file with `disposition: include` is left in `unscanned`, `staged`, `in_progress`, `changed_need_rescan`, or `new_need_rescan` at finish time;
- `partial` files are allowed only if a follow-up task still exists and the scan is not being declared complete;
- every file marked `full` has at least one evidence reference.
- every included regular file and symlink has a non-null current `content_sha256`.
- every `full` file has `approved_content_sha256` equal to its current inventory `content_sha256`.
- the exact state root is absent from both frontiers and from the canonical source snapshot payload; at most one excluded `scan_state` sentinel may represent it in inventory.

## Source snapshot checks
- rebuild inventory immediately before completion rather than trusting the initialization snapshot.
- current paths, dispositions, content hashes, and resolved ref SHAs exactly match `file-inventory.json.snapshot`.
- `file-inventory.json.repositories[*].active_branch` is non-empty and `active_commit_sha` is a full 40-character lowercase hexadecimal SHA.
- `understanding.json.repository.active_branch` and `active_commit_sha` exactly match the inventory repository record and the active checkout normalized from `git branch --show-current`/`git rev-parse HEAD` (`detached@<sha>` when detached).
- `run-report.md` records the same active branch and full commit SHA.
- in `diff` mode, `resolved_target_sha` exactly equals the accepted active commit SHA.
- recomputing the canonical sorted snapshot payload yields `file-inventory.json.snapshot.digest`.
- `understanding.json.repository.source_snapshot_digest` equals the accepted inventory snapshot digest.
- if any new, changed, renamed, or deleted path appears, return it to the frontier and do not complete the Goal.

## Knowledge checks
- no major C4 level is skipped: Context before Container, Container before Component, Component before Code.
- the knowledge frontier is empty: if the tree clearly contains migrations, routes, deployables, schedulers, or integration adapters, the corresponding sections in `understanding.json` are no longer empty.
- `hypotheses.json.items` is empty at finish time.
- `understanding.json` does not carry an embedded `evidence_index` at finish time.
- every current approved index node is backed by active evidence in `evidence-ledger.json`.
- every active `present` evidence `source_sha256` matches the current approved file fingerprint. `role = claim` has non-empty resolving `supports_paths`; `role = coverage` may have empty `supports_paths` and creates no artificial ontology node.
- every active `deletion` evidence uses the last approved/base hash, points to a file absent from the accepted target snapshot, and has empty `supports_paths`. Non-empty `removes_paths` do not resolve in final `understanding.json`; empty `removes_paths` require explicit Reviewer confirmation that no stale claim remains.
- superseded/retired evidence retains audit fields and valid `superseded_by` links but is exempt from current hash/pointer checks.

## Staging checks
- every `staging/*.analysis.json` has a matching `staging/*.review.json`.
- no review file is missing a `decision`.
- no canonical state change was applied from a rejected review.
- every evidence lifecycle transition was explicitly staged and reviewer-approved.
- every deletion evidence with empty `removes_paths` appears in the matching review's `verified_no_stale_claim_deletions`.

## Goal audit checks
- `goal-audit.json.blocker_audit.fingerprint` is `null` at completion.
- `goal-audit.json.blocker_audit.consecutive_goal_turns` is `0` at completion.
- `goal-audit.json.goal_epoch` belongs to the current built-in Goal instance; a newly created or resumed blocked Goal did not inherit the old active streak.

## Suggested command-level sanity checks
Use the best tool available in the environment. Examples:
- JSON syntax: `python -m json.tool <file>`
- unresolved frontier search: `rg '"status": "(unscanned|staged|in_progress|partial|changed_need_rescan|new_need_rescan)"' .codex/c4-scan`
- open tasks search: `rg '"status": "(todo|in_progress|blocked)"' .codex/c4-scan/scan-plan.json`
- open hypotheses search: `jq '.items | length' .codex/c4-scan/hypotheses.json`

Do not mark the built-in Goal complete until these checks pass. A user-accepted partial checkpoint is still not completion of the full-scan Goal.
