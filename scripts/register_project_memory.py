#!/usr/bin/env python3
"""Install or refresh the managed C4 memory block in a repository AGENTS.md."""

from __future__ import annotations

import argparse
import os
import stat
import tempfile
from pathlib import Path


START_MARKER = b"<!-- c4-memory:start -->"
END_MARKER = b"<!-- c4-memory:end -->"


def display_path(path: Path, repo_root: Path) -> str:
    try:
        return path.relative_to(repo_root).as_posix()
    except ValueError:
        return str(path)


def render_block(repo_root: Path, state_root: Path) -> bytes:
    paths = {
        "index": display_path(state_root / "understanding.json", repo_root),
        "status": display_path(state_root / "scan-status.json", repo_root),
        "hypotheses": display_path(state_root / "hypotheses.json", repo_root),
        "evidence": display_path(state_root / "evidence-ledger.json", repo_root),
    }
    block = f"""{START_MARKER.decode()}
# C4 repository memory

- At the start of every new task or thread in this repository, check whether `{paths['index']}` exists. If it does, read it before broad codebase exploration and use it as the default ontological map for reasoning about system purpose, containers, components, responsibilities, interfaces, data, and key paths.
- Treat the index as context compression and a retrieval map, not as a substitute for current source. Check `{paths['status']}` for coverage and `{paths['hypotheses']}` for open knowledge gaps. When a claim matters or the index may be stale, follow `{paths['evidence']}` and verify the referenced source files.
- If the index is absent, incomplete, or stale, continue with normal repository discovery. Do not invoke or refresh `$scan-codebase-c4` unless the user explicitly asks.
{END_MARKER.decode()}"""
    return block.encode("utf-8")


def install_block(existing: bytes, block: bytes) -> tuple[bytes, str]:
    start_count = existing.count(START_MARKER)
    end_count = existing.count(END_MARKER)

    if start_count != end_count or start_count > 1:
        raise ValueError(
            "AGENTS.md contains malformed or duplicate C4 memory markers; "
            "resolve them without overwriting user-authored rules"
        )

    if start_count == 1:
        start = existing.index(START_MARKER)
        end = existing.index(END_MARKER, start) + len(END_MARKER)
        return existing[:start] + block + existing[end:], "updated"

    if not existing:
        return block + b"\n", "created"

    separator = b"\n" if existing.endswith((b"\n", b"\r")) else b"\n\n"
    return existing + separator + block + b"\n", "appended"


def read_regular_file(path: Path) -> tuple[bytes, int] | tuple[bytes, None]:
    if not os.path.lexists(path):
        return b"", None

    file_stat = path.lstat()
    if not stat.S_ISREG(file_stat.st_mode):
        raise ValueError(f"refusing non-regular AGENTS.md: {path}")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    with os.fdopen(descriptor, "rb") as handle:
        return handle.read(), stat.S_IMODE(file_stat.st_mode)


def atomic_write(path: Path, content: bytes, mode: int | None) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.c4-memory.", dir=path.parent
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            os.fchmod(handle.fileno(), mode if mode is not None else 0o644)
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--state-root", required=True, type=Path)
    parser.add_argument(
        "--confirm-semantic-checks",
        action="store_true",
        help=(
            "confirm that existing AGENTS.md instructions were reviewed for "
            "equivalent or conflicting unmarked C4 memory rules"
        ),
    )
    args = parser.parse_args()

    if not args.confirm_semantic_checks:
        parser.error(
            "read AGENTS.md, complete the semantic duplicate/conflict checks in "
            "references/PROJECT_MEMORY_INTEGRATION.md, then rerun with "
            "--confirm-semantic-checks"
        )

    repo_root = args.repo_root.expanduser().resolve()
    state_root = args.state_root.expanduser()
    if not state_root.is_absolute():
        state_root = repo_root / state_root
    state_root = state_root.resolve()

    if not repo_root.is_dir():
        parser.error(f"repository root is not a directory: {repo_root}")
    index_path = state_root / "understanding.json"
    if not index_path.is_file():
        parser.error(f"C4 index does not exist: {index_path}")

    agents_path = repo_root / "AGENTS.md"
    try:
        existing, existing_mode = read_regular_file(agents_path)
        updated, action = install_block(existing, render_block(repo_root, state_root))
    except (OSError, ValueError) as error:
        parser.error(str(error))

    if updated == existing:
        action = "unchanged"
    else:
        atomic_write(agents_path, updated, existing_mode)
    print(f"{action}: {agents_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
