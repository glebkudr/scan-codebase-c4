# Diff Mode

Use diff mode when the user asks to refresh an existing scan after changes or when both a base ref and a target ref are available.

## Inputs
Capture these values in state:
- `base_ref`
- `target_ref`
- `resolved_base_sha`
- `resolved_target_sha`
- one or more repository roots

The final index always describes the currently active checkout. Capture its
normalized `active_branch` and `active_commit_sha` as well. When `target_ref` is
provided, require `resolved_target_sha` to equal `active_commit_sha`; if it does
not, stop before discovery and select the target checkout explicitly. Do not
silently scan a different ref while recording the active branch as metadata.

## Discovery
Prefer git-aware discovery:
- `git diff --name-status <base>...<target>` for changed paths
- `git show <target>:<path>` or equivalent file reads for added or modified files
- only read full files when the diff alone is not enough to understand the semantic change

## Scan-status mapping
Mirror the deterministic worker behavior:
- unchanged files in the new tree stay `full`
- added files become `new_need_rescan`
- modified or renamed targets become `changed_need_rescan`
- deleted old paths become `removed`

Keep an unchanged file `full` only when its current `content_sha256` equals its stored `approved_content_sha256`. Ref names alone are not stable source identity.

## Analysis rules
- Start from diffs, not from full file rereads.
- For `A` files, the diff is the full content. Treat it like a new file scan.
- For `M` or renamed files, reason about the semantic impact of the diff first. Read the full file only when context is unclear.
- For `D` files, remove stale knowledge from `understanding.json`.

## Negative evidence for deletions
A deletion cannot provide a positive code snippet. Use this evidence pattern instead:
- `source_state`: `deleted`
- `source_sha256`: hash of the last approved or base-ref bytes, never a hash of nonexistent target bytes
- `snippet`: `File or code block was deleted.`
- `supports_paths`: `[]`
- `removes_paths`: identify JSON paths actually removed from `understanding.json`; leave empty when surviving evidence keeps all affected nodes valid
- `reasoning`: explain that the file disappeared in the diff and why the old description is now stale

On approval, retire active positive evidence for the deleted file through reviewed `evidence_transitions`. Keep it in the ledger as history and use the new deletion evidence as the active proof of absence. If `removes_paths` is empty, require the Reviewer to confirm explicitly that no stale ontology claim remains.

## Commit behavior
- Approved modified or added files become `full`.
- Deleted files remain `removed` in `scan-status.json`.
- If a changed file was only partially understood, keep it `partial` and leave a follow-up task open instead of marking it `full`.
