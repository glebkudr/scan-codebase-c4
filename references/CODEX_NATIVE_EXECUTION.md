# Codex-Native Execution

This skill should lean on Codex strengths instead of emulating the old Python worker literally.

## Preferred repository operations
- Use native file search and symbol search first.
- When falling back to shell, prefer `rg --files` for file discovery and `rg` for text search.
- Use git-aware reads for diffs and historical paths.
- Batch related reads together whenever possible.
- Edit canonical state files directly with the agent's file-editing tools or patch tools.

## Discovery strategy
1. Start from repo structure.
2. Find entry points, deployment descriptors, docs, configuration, routes, migrations, jobs, and adapters.
3. Cluster files into container and component boundaries.
4. Read only the files needed to advance the active task.

## Good uses of bulk mode
Bulk mode is appropriate for:
- migrations
- fixtures
- generated route registries
- repetitive configuration families
- event schema directories

## Avoid these anti-patterns
- do not recreate the old 4-prompt backend inside a single giant prompt;
- do not keep re-reading the same files without changing plan or state;
- do not mark a file `full` before evidence is staged and review-approved;
- do not end on a generic mop-up task;
- do not ask the user for clarification when the repository itself can answer the question.

## State hygiene
- Load existing state first.
- Make minimal, coherent updates to state files.
- Keep `run-report.md` readable for humans, but keep canonical machine state in JSON.
