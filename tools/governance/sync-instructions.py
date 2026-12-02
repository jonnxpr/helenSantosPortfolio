#!/usr/bin/env python3
"""Manifest-driven idempotent instruction synchronizer with `--check` mode."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DAG_MANIFEST = ROOT / "tools" / "governance" / "instruction-sync-manifest.json"
DAG_HINT = (
    "- For non-trivial tasks, instantiate the `Template DAG 100% compliance` from "
    "`orchestrate-multi-agents`; owners/tasks may be reduced only when not applicable, "
    "but mandatory gates cannot be removed."
)
HEADER = "## Mandatory multi-agent orchestration skill"


def load_targets() -> list[Path]:
    data = json.loads(DAG_MANIFEST.read_text(encoding="utf-8"))
    targets: list[Path] = []
    for raw in data.get("targets", []):
        path = (ROOT / raw).resolve()
        if ROOT not in path.parents and path != ROOT:
            raise ValueError(f"target outside repo root: {raw}")
        targets.append(path)
    return targets


def write_lf(path: Path, content: str) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Synchronize or check canonical orchestration hints across manifest targets."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify synchronization without modifying files (exits 1 on drift).",
    )
    args = parser.parse_args()

    drifted: list[str] = []
    for path in load_targets():
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        if HEADER not in text or DAG_HINT in text:
            continue
        rel = path.relative_to(ROOT).as_posix()
        drifted.append(rel)
        if args.check:
            continue

        start = text.find(HEADER)
        end = text.find("\n## ", start + 1)
        if end == -1:
            block = text[start:].rstrip() + "\n" + DAG_HINT + "\n"
            updated = text[:start] + block
        else:
            block = text[start:end].rstrip() + "\n" + DAG_HINT + "\n"
            updated = text[:start] + block + text[end:]
        write_lf(path, updated)

    if args.check:
        if drifted:
            for item in drifted:
                print(f"drift: {item}", file=sys.stderr)
            return 1
        print("ok")
        return 0

    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
