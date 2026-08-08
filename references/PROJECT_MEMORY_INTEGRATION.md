# Project Memory Integration

## Goal

Register the C4 scan as persistent, repository-scoped memory so every future agent thread checks and uses the ontological index before broad repository exploration.

## When to apply

1. Apply this procedure during Goal initialization after resolving the repository root and state root.
2. Ensure `<state-root>/understanding.json` exists before registering it.
3. Verify registration again before marking the built-in Goal complete.

## Target and safety rules

1. Target only `<repository-root>/AGENTS.md`.
2. Do not edit an inherited `AGENTS.md` above the repository root or a nested `AGENTS.md` below it.
3. Create the repository-root `AGENTS.md` when it is absent.
4. Preserve every unrelated existing instruction byte-for-byte apart from any newline needed before the appended block.
5. Use repository-relative POSIX paths when the state root is inside the repository. Use an absolute path only for an explicitly external state root.
6. If the file already contains an unmarked rule that covers both duties below, preserve it and do not append a duplicate:
   1. check/read the C4 index at the start of every new task or thread when it exists
   2. use it as the repository map for reasoning and source retrieval
7. If an existing rule covers only one duty, add the managed block so both duties are explicit.
8. If a managed block already exists, replace it in place with the current paths. Keep exactly one managed block.
9. Do not overwrite a conflicting user-authored rule. Report the conflict as a blocker instead of silently weakening either rule.

## Managed block

Resolve the placeholders and install this block:

```markdown
<!-- c4-memory:start -->
# C4 repository memory

- At the start of every new task or thread in this repository, check whether `<index-path>` exists. If it does, read it before broad codebase exploration and use it as the default ontological map for reasoning about system purpose, containers, components, responsibilities, interfaces, data, and key paths.
- Treat the index as context compression and a retrieval map, not as a substitute for current source. Check `<status-path>` for coverage and `<hypotheses-path>` for open knowledge gaps. When a claim matters or the index may be stale, follow `<evidence-path>` and verify the referenced source files.
- If the index is absent, incomplete, or stale, continue with normal repository discovery. Do not invoke or refresh `$scan-codebase-c4` unless the user explicitly asks.
<!-- c4-memory:end -->
```

Use these values:

- `<index-path>` = `<state-root>/understanding.json`
- `<status-path>` = `<state-root>/scan-status.json`
- `<hypotheses-path>` = `<state-root>/hypotheses.json`
- `<evidence-path>` = `<state-root>/evidence-ledger.json`

## Deterministic helper

1. Read `AGENTS.md` first and apply the semantic duplicate/conflict checks above.
2. When no equivalent unmarked rule or conflict exists, run:

```bash
python3 <skill-root>/scripts/register_project_memory.py \
  --repo-root <repository-root> \
  --state-root <state-root> \
  --confirm-semantic-checks
```

The confirmation flag is an explicit assertion that the semantic duplicate/conflict checks in step 1 were completed. The deterministic helper validates managed markers but cannot infer whether unmarked natural-language rules are equivalent or conflicting.

3. Re-open `AGENTS.md` and verify:
   1. the resolved index path is correct
   2. exactly one managed block exists
   3. unrelated project rules remain intact

Registration is not permission to run a scan in a future thread. The installed rule retrieves an existing index; the skill remains explicitly invoked only.
