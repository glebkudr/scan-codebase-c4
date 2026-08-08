# State Model

Default state root: `.codex/c4-scan/`

Current canonical schema version: `2.0`.

Use repo-relative paths when scanning one repository. If scanning multiple repositories, prefix each file key with `<repo-id>:` and keep `repo_id` on every record.

## Canonical files

### `file-inventory.json`
Purpose: the master inventory of what should and should not be described.

Top-level shape:
- `schema_version`: string
- `repositories`: array of `{ id, root, scan_mode, target_ref, base_ref }`
- `files`: array of file records
- `summary`: counts by disposition and file type
- `updated_at`: ISO timestamp

Each file record should contain at least:
- `path`: repository-relative path or `<repo-id>:<path>` in multi-repo mode
  - Excluded subtree sentinels may end in `/` when one record intentionally stands for a heavyweight excluded directory such as `node_modules/` or `target/`
- `repo_id`: string
- `bytes`: integer or `null` when unknown
- `file_type`: `regular`, `symlink`, or `subtree_sentinel`
- `content_sha256`: SHA-256 of included regular-file bytes; for an included symlink, SHA-256 of its link-target text; `null` for excluded sentinels or deleted/missing paths
- `language`: best-effort language identifier or `null`
- `disposition`: `include` or `exclude`
- `reason`: one of `source`, `config`, `docs`, `test`, `generated`, `binary`, `vendored`, `empty`, `ignored`, `deleted`, `missing`, `user_excluded`, `non_code_noise`, `scan_state`
- `c4_hints`: array of likely levels or sections, for example `Context`, `Container`, `Component`, `Code`, `api_surface`, `data_schema`
- `notes`: array of strings

When the state root is inside a repository, exclude its exact contents unconditionally. Optionally record one `subtree_sentinel` with `reason = scan_state`, but omit that sentinel and all state files from the source snapshot payload. This exclusion applies even when the state path is tracked, non-hidden, or returned by the discovery command.

Each `repositories` record should also preserve user-provided refs and their immutable resolutions:
- `base_ref` and `target_ref`: original names or `null`
- `resolved_base_sha` and `resolved_target_sha`: resolved commit SHAs or `null`
- `active_branch`: the active checkout branch name for the accepted source snapshot; use `detached@<full-sha>` for a detached checkout
- `active_commit_sha`: the full 40-character SHA for the accepted source snapshot

The top-level `snapshot` contains:
- `algorithm`: `sha256`
- `digest`: digest produced by `scripts/snapshot_digest.py`
- `captured_at`: ISO timestamp

The exact digest payload is:

```json
{
  "files": [
    {
      "content_sha256": "<string-or-null>",
      "disposition": "<string>",
      "file_type": "<string>",
      "path": "<POSIX-path>",
      "reason": "<string>",
      "repo_id": "<string>"
    }
  ],
  "repositories": [
    {
      "id": "<string>",
      "resolved_base_sha": "<string-or-null>",
      "resolved_target_sha": "<string-or-null>"
    }
  ]
}
```

Sort repositories by `id` and files by `(repo_id, path)` using Unicode code-point order. Reject duplicate ids or file keys. Exclude state-root records and all timestamps. Serialize with Python `json.dumps(payload, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))`, encode as UTF-8 with no trailing newline, and take lowercase SHA-256. Use `scripts/snapshot_digest.py` for computation and verification rather than reproducing this algorithm ad hoc. Treat the digest as source identity, not merely as a cache hint.

### `scan-status.json`
Purpose: resumable per-file lifecycle with staged -> approved -> committed semantics.

Top-level shape:
- `schema_version`: string
- `files`: object keyed by path
- `summary`: counts by status
- `history`: append-only event log
- `updated_at`: ISO timestamp

Each `files[path]` entry should contain at least:
- `status`: one of `unscanned`, `in_progress`, `staged`, `partial`, `full`, `ignored`, `missing`, `removed`, `changed_need_rescan`, `new_need_rescan`
- `task_id`: current owning task or `null`
- `selection_mode`: `explicit`, `bulk`, or `null`
- `last_review_decision`: `approved`, `rejected`, or `null`
- `evidence_refs`: array of current active evidence ids such as `task-004:backend/app/api/analysis.py`, referring to entries stored in `evidence-ledger.json`; replace stale refs after approved refresh/deletion while retaining historical ledger entries
- `approved_content_sha256`: the inventory hash reviewed when the file became `full`; otherwise `null`
- `updated_at`: ISO timestamp

Recommended history event shape:
- `timestamp`
- `task_id`
- `action`: `stage`, `approve`, `commit`, `rollback`, `mark_partial`, `mark_missing`
- `paths`: array of file keys
- `notes`: optional string

### `scan-plan.json`
Purpose: the planner's task graph.

Top-level shape:
- `schema_version`: string
- `active_task_id`: string or `null`
- `tasks`: array of task objects
- `updated_at`: ISO timestamp

Each task should contain at least:
- `id`
- `title`
- `c4_level`: `Context`, `Container`, `Component`, or `Code`
- `status`: `todo`, `in_progress`, `done`, `blocked`, or `cancelled`
- `frontier_kind`: `file`, `knowledge`, or `mixed`
- `goal`
- `scope`
- `acceptance_criteria`: array of explicit checks
- `selection_mode`: `explicit` or `bulk`
- `candidate_files`: ordered array of file keys
- `depends_on`: array of task ids
- `notes`: array of strings

### `hypotheses.json`
Purpose: low-confidence questions that still need verification.

Top-level shape:
- `schema_version`: string
- `items`: array of hypothesis objects
- `updated_at`: ISO timestamp

Each hypothesis should contain at least:
- `id`
- `question`
- `status`: usually `open`; use `resolved` only transiently inside staged artifacts, not in the canonical open list
- `related_paths`: array of file keys
- `related_c4_level`: string or `null`
- `created_by_task`: task id or `null`
- `notes`: array of strings

### `understanding.json`
Purpose: high-confidence, context-compressed ontological architecture index used to retrieve where and how repository logic works.

Top-level shape:
- `schema_version`: string
- `repository`: metadata such as `roots`, `scan_mode`, and `updated_at`
- `c4`: repository understanding in strict top-down order
- `supporting_views`: non-C4 slices that still matter for maintenance and Q&A
- `coverage`: summary counts

Notes:
- `understanding.json` is the final architecture artifact and should stay readable.
- `repository.source_snapshot_digest` identifies the final source snapshot described by the index.
- `repository.active_branch` and `repository.active_commit_sha` identify the active checkout branch and commit described by the accepted source snapshot.
- Do not embed the raw evidence ledger into this file.
- On resume, older state roots may still carry a legacy `evidence_index`; migrate that content into `evidence-ledger.json` and then remove it from `understanding.json`.

Recommended `c4` shape:
- `context`: `{ system_name, system_purpose, actors, external_systems, domains, user_journeys }`
- `containers`: array of containers

Each container should contain at least:
- `id`
- `name`
- `description`
- `technology`
- `entrypoints`
- `deploy_units`
- `components`: array of component objects

Each component should contain at least:
- `id`
- `name`
- `description`
- `responsibilities`
- `key_paths`
- `interfaces`
- `data_owned`
- `depends_on`
- `important_code`

Recommended `supporting_views` keys:
- `domain_glossary`
- `api_surface`
- `data_schema`
- `authn_authz`
- `workflows_jobs`
- `configuration`
- `deployment_topology`
- `external_integrations`
- `observability`
- `testing_strategy`
- `i18n_l10n`
- `security_posture`

### `evidence-ledger.json`
Purpose: audit-only evidence registry used during review, commit safety, resume, and validation.

Top-level shape:
- `schema_version`: string
- `items`: object keyed by evidence id
- `updated_at`: ISO timestamp

Recommended `items[evidence_id]` shape:
- `task_id`
- `file_path`
- `status`: `active`, `superseded`, or `retired`
- `role`: `claim`, `coverage`, or `deletion`
- `source_state`: `present` or `deleted`
- `source_sha256`: for `present`, the exact reviewed content hash; for `deleted`, the last approved/base-revision content hash of the bytes proven absent in the target
- `line_ref`
- `snippet`
- `reasoning`
- `supports_paths`: JSON Pointer paths in `understanding.json` supported by this evidence
- `removes_paths`: JSON Pointer paths whose absence is supported by deletion evidence
- `superseded_by`: array of newer evidence ids

Lifecycle rules:
- Current architectural support uses `status = active`, `role = claim`, `source_state = present`, non-empty `supports_paths`, and empty `removes_paths`.
- A reviewed file with no architecture-bearing statement uses `status = active`, `role = coverage`, `source_state = present`, and empty `supports_paths`/`removes_paths`. This proves coverage without inventing an ontology node.
- Deletion evidence uses `status = active`, `role = deletion`, `source_state = deleted`, and `supports_paths = []`; the file must be absent at the accepted target snapshot.
- `deletion.removes_paths` may be empty when the surviving active evidence still supports every affected ontology node and the Reviewer explicitly verifies that no stale claim remains. When it is non-empty, matching remove patches are required.
- When a changed file is re-approved, transition its old active evidence to `superseded` and point `superseded_by` to the new evidence.
- When a file/claim is removed, transition old active positive evidence to `retired` and point `superseded_by` to the approved deletion evidence.
- Keep historical entries for audit, but do not require their hashes or JSON pointers to match the current repository/index.

## Schema migration: `1.x -> 2.0`

Perform this migration before resuming task execution:

1. Back up nothing outside the state root and preserve all canonical knowledge in `understanding.json` provisionally.
2. Move root-level legacy staging artifacts into `staging/legacy-v1/` as audit history. Do not validate them as current `2.0` staged work.
3. Migrate embedded `understanding.json.evidence_index` into `evidence-ledger.json`, then remove the embedded field.
4. Convert every legacy evidence entry to historical form:
   1. `status = retired`
   2. infer `role = claim` when `supports_paths` is non-empty, otherwise `coverage`
   3. `source_state = present`
   4. keep a known source hash, otherwise set `source_sha256 = null`
   5. set missing `removes_paths` and `superseded_by` to empty arrays
   6. record a lifecycle reason that current support must be reacquired under schema `2.0`
5. For every included legacy file previously marked `full`:
   1. clear current `evidence_refs`
   2. set `approved_content_sha256 = null`
   3. move status to `changed_need_rescan`
   4. append a specific re-review task; do not discard historical ledger entries
6. Rebuild inventory with `file_type`, content fingerprints, immutable ref resolutions, state-root exclusion, and the canonical snapshot payload.
7. Preserve completed legacy tasks as history, clear a stale `active_task_id`, and requeue any interrupted task explicitly.
8. Preserve open hypotheses and provisional ontology knowledge, but require final active `2.0` evidence for every current material claim.
9. If `goal-audit.json` lacks `goal_epoch`, generate a bootstrap UUID for the currently reused Goal and reset its active blocker fingerprint/count to avoid inheriting an unverifiable streak.
10. Set all migrated canonical `schema_version` fields to `2.0` and record the migration in `run-report.md` plus `scan-status.json.history`.

Never infer a reviewed `2.0` hash from a legacy `full` status alone. The conservative rescan is required for current-proof validation.

### `goal-audit.json`
Purpose: durable evidence for the built-in Goal's three-consecutive-turn blocked threshold; it must not mirror or replace built-in Goal status.

Top-level shape:
- `schema_version`
- `goal_epoch`: UUID generated after each successful `create_goal`; retain it only while reusing that exact Goal instance
- `goal_objective_sha256`: fingerprint of the resolved built-in Goal objective; use it to prevent blocker streaks leaking between distinct Goals
- `blocker_audit`: object with:
  - `fingerprint`: stable normalized blocker fingerprint or `null`
  - `consecutive_goal_turns`: integer, reset to `0` after meaningful progress, blocker change, or resuming a blocked Goal
  - `first_seen_at`: ISO timestamp or `null`
  - `last_seen_at`: ISO timestamp or `null`
  - `observations`: append-only array of `{ goal_epoch, timestamp, fingerprint, summary, progress_made }`
- `updated_at`

### `run-report.md`
Purpose: a human-readable audit log.

Keep these sections:
- scan metadata
- current frontier snapshot
- cycle log
- open hypotheses summary
- validation summary

## Staging files

### `staging/<task-id>.analysis.json`
A task-local staged payload produced by the analyst pass.

### `staging/<task-id>.review.json`
A task-local reviewer decision. Canonical state changes are allowed only when this file says `decision: approved`.

See `references/OUTPUT_CONTRACT.md` for the exact staged payload contract.
