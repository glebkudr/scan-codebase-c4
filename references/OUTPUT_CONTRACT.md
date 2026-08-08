# Output Contract

This skill keeps each Goal task auditable through explicit staged analysis and review artifacts.

## Staged analyst payload
Path: `staging/<task-id>.analysis.json`

Ownership:
- The Analyst writes this file directly.
- The Orchestrator validates it, then decides whether to dispatch review.
- The Analyst should acknowledge completion with a short note, not by pasting the full JSON into chat.

Recommended shape:
- `schema_version`: `2.0`
- `task`: `{ id, title, c4_level, selection_mode }`
- `source_batch`: `{ candidate_files, included_files, omitted_files, requested_followups }`
- `analysis`:
  - `understanding_patch`: RFC 6902 patch operations targeting `understanding.json`
  - `resolved_hypotheses`: array of `{ id, resolution }`
  - `new_hypotheses`: array of hypothesis objects to append to `hypotheses.json`
  - `evidence`: array of evidence objects
  - `evidence_transitions`: array of `{ evidence_id, to_status, superseded_by, reason }` for current ledger entries invalidated by approved refresh/deletion work
  - `required_context_files`: array of additional full files required by the reviewer, usually empty
- `status`: always `staged`
- `created_at`

## Evidence rules
- In full scans, emit one evidence object for every included file.
- In diff scans, emit one evidence object for every diff item in the selected batch.
- If a file is trivial, emit a trivial evidence item instead of omitting it.
- Use the exact keys below. Do not substitute aliases such as `file` for `file_path` or `relevance` for `reasoning`.
- Evidence object shape:
  - `id`: stable and preferably deterministic, for example `task-007:backend/app/prompts/PDAC/do.md`
  - `file_path`
  - `status`: `active` for every new staged evidence object
  - `role`: `claim`, `coverage`, or `deletion`
  - `source_state`: `present` or `deleted`
  - `source_sha256`: for `present`, the exact inventory hash reviewed; for `deleted`, the last approved/base-revision hash of the removed bytes
  - `line_ref`: a line range like `25-40`, a symbol name, or a diff hunk label
  - `snippet`
  - `reasoning`
  - `supports_paths`: array of JSON Pointer paths in `understanding.json`
  - `removes_paths`: empty for positive evidence; deletion evidence records removed JSON Pointer paths here and leaves `supports_paths` empty
  - `superseded_by`: empty for new active evidence

Role rules:
- `claim`: use for an architecture-bearing statement; require non-empty `supports_paths`.
- `coverage`: use for a reviewed trivial/non-architectural file; allow empty `supports_paths` and do not create an artificial ontology node.
- `deletion`: require `source_state = deleted` and empty `supports_paths`; allow empty `removes_paths` only when the Reviewer explicitly verifies that no stale ontology claim remains.

## Patch rules
- Use RFC 6902 operations.
- Favor precise `add`, `replace`, and `remove` operations.
- Do not mutate canonical files directly during analysis. Put intended changes in `understanding_patch` first.
- Patch paths are rooted at `understanding.json` itself, for example `/c4/context/system_purpose`, not `/understanding/c4/context/system_purpose`.
- Do not replace the entire `supporting_views` object when only one child entry is changing; patch the exact child path instead.
- In diff mode, deleted files create negative evidence whose `source_state = deleted` and `source_sha256` identifies the removed base bytes. Add `remove` operations and `removes_paths` only for ontology nodes that actually become stale; do not remove a node still supported by surviving active evidence.

## Reviewer decision
Path: `staging/<task-id>.review.json`

Ownership:
- The Reviewer writes this file directly.
- The Orchestrator validates it, then either commits canonical state or sends the rejection back to the Analyst.
- The Reviewer should acknowledge completion with a short note, not by pasting the full JSON into chat.

Recommended shape:
- `schema_version`
- `task_id`
- `decision`: `approved` or `rejected`
- `feedback`: array of reviewer findings or an approval note
- `verified_evidence_ids`: array
- `verified_evidence_transitions`: array of transitioned historical evidence ids
- `verified_no_stale_claim_deletions`: deletion evidence ids with empty `removes_paths` that the Reviewer confirmed require no ontology mutation
- `unsupported_patch_paths`: array of JSON Pointer paths that were not sufficiently supported
- `created_at`

## Commit contract
After approval, commit in this order:
1. Apply `understanding_patch` to `understanding.json`.
2. Remove resolved items from `hypotheses.json` and append new hypotheses.
3. Mark the task `done` in `scan-plan.json` and clear `active_task_id`.
4. Update `scan-status.json`:
   - analyzed files become `full` on successful commit and receive `approved_content_sha256` from the reviewed inventory;
   - rejected work rolls back to the previous status;
   - missing files become `missing`;
   - diff deletions stay `removed`.
5. Copy or index evidence into `evidence-ledger.json`.
   - apply approved `evidence_transitions` before inserting new active evidence;
   - keep superseded/retired entries as audit history;
   - replace current `scan-status` evidence refs for refreshed files with active evidence ids.
6. Keep `understanding.json` free of the raw evidence ledger; it is the final architecture artifact, not the audit trail.
7. Append a cycle entry to `run-report.md`.

## Rejection contract
If review fails:
- do not apply the patch;
- do not mark files `full`;
- keep the canonical understanding unchanged;
- record reviewer feedback and revise the staged analysis until it can pass.
