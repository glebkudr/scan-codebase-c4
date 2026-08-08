#!/usr/bin/env python3
"""Compute or verify the canonical digest for a C4 file inventory."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


REPOSITORY_FIELDS = ("id", "resolved_base_sha", "resolved_target_sha")
FILE_FIELDS = (
    "repo_id",
    "path",
    "disposition",
    "reason",
    "file_type",
    "content_sha256",
)


def select_fields(
    record: dict[str, Any], fields: tuple[str, ...], kind: str
) -> dict[str, Any]:
    missing = [field for field in fields if field not in record]
    if missing:
        raise ValueError(f"{kind} record is missing required fields: {', '.join(missing)}")
    return {field: record[field] for field in fields}


def canonical_payload(inventory: dict[str, Any]) -> dict[str, Any]:
    repositories = [
        select_fields(record, REPOSITORY_FIELDS, "repository")
        for record in inventory.get("repositories", [])
    ]
    files = [
        select_fields(record, FILE_FIELDS, "file")
        for record in inventory.get("files", [])
        if record.get("reason") != "scan_state"
    ]

    repositories.sort(key=lambda record: record["id"])
    files.sort(key=lambda record: (record["repo_id"], record["path"]))

    repository_ids = [record["id"] for record in repositories]
    file_keys = [(record["repo_id"], record["path"]) for record in files]
    if len(repository_ids) != len(set(repository_ids)):
        raise ValueError("duplicate repository id in inventory")
    if len(file_keys) != len(set(file_keys)):
        raise ValueError("duplicate (repo_id, path) file key in inventory")

    return {"files": files, "repositories": repositories}


def compute_digest(inventory: dict[str, Any]) -> str:
    serialized = json.dumps(
        canonical_payload(inventory),
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("inventory", type=Path)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail unless the computed digest equals inventory.snapshot.digest",
    )
    args = parser.parse_args()

    with args.inventory.open("r", encoding="utf-8") as handle:
        inventory = json.load(handle)
    digest = compute_digest(inventory)

    if args.check:
        stored = inventory.get("snapshot", {}).get("digest")
        if stored != digest:
            parser.error(f"snapshot digest mismatch: stored={stored!r} computed={digest}")
    print(digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
