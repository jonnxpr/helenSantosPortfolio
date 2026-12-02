#!/usr/bin/env python3
"""Cross-platform installer for the Conventional Commits `commit-msg` Git hook.

Supports installing into:
- The hosting repository (default when no flags are provided)
- Explicit repository paths (`--target <path>` or positional arguments)
- All Git repositories discovered under `--workspace-root <dir>` (skipping Git
  worktrees by default unless `--include-worktrees` is passed)

Preserves any pre-existing third-party `commit-msg` hook as `commit-msg.user-backup`
so hooks chain safely, and writes LF line endings with executable permissions.
"""

from __future__ import annotations

import argparse
import os
import stat
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
HOOK_SOURCE = SCRIPT_DIR / "commit-msg"
MARKER = "preflight-prompt-commit-msg-hook"

SKIP_DIRS = {
    ".git",
    ".history",
    "node_modules",
    "__pycache__",
    "bin",
    "build",
    "dist",
    "target",
    ".gradle",
    ".venv",
    "venv",
    "mirrors",
}


def discover_git_repos(workspace_root: Path, include_worktrees: bool = False) -> list[Path]:
    found: list[Path] = []
    if not workspace_root.is_dir():
        return found

    queue = [workspace_root.resolve()]
    while queue:
        current = queue.pop(0)
        git_marker = current / ".git"
        if git_marker.exists():
            if git_marker.is_dir() or (git_marker.is_file() and include_worktrees):
                found.append(current)

        try:
            children = sorted(current.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            continue
        for child in children:
            if not child.is_dir() or child.name in SKIP_DIRS:
                continue
            queue.append(child)

    return sorted(set(found), key=lambda p: (len(str(p)), str(p).lower()))


def resolve_git_hooks_dir(repo: Path, include_worktrees: bool = False) -> Path | None:
    git_marker = repo / ".git"
    if git_marker.is_dir():
        return git_marker / "hooks"
    if git_marker.is_file() and include_worktrees:
        text = git_marker.read_text(encoding="utf-8", errors="ignore").strip()
        if text.startswith("gitdir:"):
            git_dir = Path(text.split("gitdir:", 1)[1].strip())
            if not git_dir.is_absolute():
                git_dir = (repo / git_dir).resolve()
            return git_dir / "hooks"
    return None


def write_executable_lf(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = content.replace("\r\n", "\n")
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(normalized)
    try:
        current_mode = os.stat(path).st_mode
        os.chmod(path, current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    except OSError:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install the Conventional Commits commit-msg hook into Git repositories."
    )
    parser.add_argument(
        "targets",
        nargs="*",
        help="Optional Git repository root paths.",
    )
    parser.add_argument(
        "--target",
        action="append",
        default=[],
        help="Explicit Git repository root path (repeatable).",
    )
    parser.add_argument(
        "--workspace-root",
        type=Path,
        default=None,
        help="Discover and install into all Git repositories under this directory.",
    )
    parser.add_argument(
        "--include-worktrees",
        action="store_true",
        help="Also install into Git worktrees (`.git` file).",
    )
    parser.add_argument(
        "--force-update",
        action="store_true",
        help="Refresh hook content even when already installed by preflight-prompt.",
    )
    args = parser.parse_args()

    if not HOOK_SOURCE.is_file():
        print(f"ERROR: Hook source not found: {HOOK_SOURCE}", file=sys.stderr)
        return 1

    hook_content = HOOK_SOURCE.read_text(encoding="utf-8").replace("\r\n", "\n")

    repo_targets: list[Path] = []
    for raw in [*args.targets, *args.target]:
        repo_targets.append(Path(raw).expanduser().resolve())

    if args.workspace_root:
        repo_targets.extend(
            discover_git_repos(args.workspace_root, include_worktrees=args.include_worktrees)
        )

    if not repo_targets:
        repo_targets.append(REPO_ROOT)

    # Deduplicate while preserving order
    seen: set[Path] = set()
    unique_targets: list[Path] = []
    for item in repo_targets:
        if item not in seen:
            seen.add(item)
            unique_targets.append(item)

    installed = 0
    skipped = 0
    failed = 0

    for repo in unique_targets:
        hooks_dir = resolve_git_hooks_dir(repo, include_worktrees=args.include_worktrees)
        if hooks_dir is None:
            print(f"[SKIP] Not an eligible git repository: {repo}")
            skipped += 1
            continue

        hook_dest = hooks_dir / "commit-msg"
        backup_dest = hooks_dir / "commit-msg.user-backup"

        try:
            if hook_dest.is_file():
                existing = hook_dest.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n")
                if MARKER in existing:
                    if existing == hook_content and not args.force_update:
                        print(f"[OK] Already up to date: {repo}")
                        installed += 1
                        continue
                    write_executable_lf(hook_dest, hook_content)
                    print(f"[UPDATED] {repo}")
                    installed += 1
                    continue

                print(f"[BACKUP] Preserving existing hook: {hook_dest} -> {backup_dest}")
                write_executable_lf(backup_dest, existing)

            write_executable_lf(hook_dest, hook_content)
            print(f"[INSTALLED] {repo}")
            installed += 1
        except OSError as exc:
            print(f"[FAIL] {repo}: {exc}", file=sys.stderr)
            failed += 1

    print(f"\nSummary: {installed} installed/updated, {skipped} skipped, {failed} failed")
    return 1 if failed > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
