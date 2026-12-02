#!/usr/bin/env python3
"""Synchronize local skills across `.agent/skills`, `.github/skills`, and `.opencode/skills`.

Guarantees zero content or frontmatter drift across multi-agent skill mirrors.
Supports `--check` for CI and pre-commit verification.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL_TREES = (
    ".agent/skills",
    ".github/skills",
    ".opencode/skills",
)


def normalize(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).strip() + "\n"


def write_lf(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Synchronize or check 3-way local skill mirrors."
    )
    parser.add_argument(
        "--source",
        default=".agent/skills",
        choices=SKILL_TREES,
        help="Canonical skill tree to propagate from (default: .agent/skills).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check parity without writing files (exits 1 on drift).",
    )
    args = parser.parse_args()

    source_root = ROOT / args.source
    if not source_root.is_dir():
        for fallback in SKILL_TREES:
            candidate = ROOT / fallback
            if candidate.is_dir():
                source_root = candidate
                break

    if not source_root.is_dir():
        print("ok (no local skill trees present)")
        return 0

    active_targets = [
        ROOT / rel_tree
        for rel_tree in SKILL_TREES
        if rel_tree != ".agent/skills" or (ROOT / ".agent").exists() or source_root == (ROOT / ".agent/skills")
    ]

    source_skills: dict[str, str] = {}
    for skill_md in sorted(source_root.glob("*/SKILL.md")):
        source_skills[skill_md.parent.name] = normalize(
            skill_md.read_text(encoding="utf-8", errors="ignore")
        )

    # Also adopt any skill that exists in a sibling tree but not yet in source_root
    for tree in active_targets:
        if not tree.is_dir():
            continue
        for skill_md in sorted(tree.glob("*/SKILL.md")):
            name = skill_md.parent.name
            if name not in source_skills:
                source_skills[name] = normalize(
                    skill_md.read_text(encoding="utf-8", errors="ignore")
                )

    drifted: list[str] = []
    for name, canonical_text in sorted(source_skills.items()):
        for tree in active_targets:
            dest = tree / name / "SKILL.md"
            rel_dest = dest.relative_to(ROOT).as_posix()
            if not dest.is_file():
                drifted.append(f"missing: {rel_dest}")
                if not args.check:
                    write_lf(dest, canonical_text)
                continue
            current_text = normalize(dest.read_text(encoding="utf-8", errors="ignore"))
            if current_text != canonical_text:
                drifted.append(f"content-drift: {rel_dest}")
                if not args.check:
                    write_lf(dest, canonical_text)

    if args.check:
        if drifted:
            for item in drifted:
                print(item, file=sys.stderr)
            return 1
        print("ok")
        return 0

    print(f"ok ({len(source_skills)} skills synchronized across {len(active_targets)} trees)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
