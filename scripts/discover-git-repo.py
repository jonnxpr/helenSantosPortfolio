#!/usr/bin/env python3
"""Worktree-safe Git repository ownership and branch discovery helper.

Resolves which Git repository owns a given file or directory path, supporting:
- Single-repo roots
- Repo roots containing nested child repositories
- Non-git workspace hubs containing multiple child repositories
- Explicit detection of Git worktrees (`.git` file vs `.git` directory)
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

SKIP_NAMES = {
    ".git",
    ".history",
    "node_modules",
    "__pycache__",
    "bin",
    "build",
    "dist",
    "target",
    ".gradle",
    ".idea",
    ".vscode",
    ".venv",
    "venv",
}


def resolve_start_dir(target: Path) -> Path:
    resolved = target.expanduser().resolve()
    if resolved.is_file():
        return resolved.parent
    return resolved


def find_ancestor_repo(start_dir: Path) -> Path | None:
    current = start_dir
    while True:
        if (current / ".git").exists():
            return current
        if current.parent == current:
            return None
        current = current.parent


def find_child_repos(root_dir: Path, include_worktrees: bool = False) -> list[Path]:
    found: list[Path] = []
    if not root_dir.is_dir():
        return found

    queue = [root_dir]
    while queue:
        current = queue.pop(0)
        try:
            children = sorted(current.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            continue
        for child in children:
            if not child.is_dir() or child.name in SKIP_NAMES:
                continue
            git_marker = child / ".git"
            if git_marker.exists():
                if git_marker.is_file() and not include_worktrees:
                    continue
                found.append(child.resolve())
                continue
            queue.append(child)

    return sorted(set(found), key=lambda p: (len(str(p)), str(p).lower()))


def git_output(repo_root: Path, *args: str) -> str | None:
    try:
        res = subprocess.run(
            ["git", "-C", str(repo_root), *args],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except OSError:
        pass
    return None


def build_repo_payload(repo_root: Path, message: str, include_worktrees: bool = False) -> dict:
    git_marker = repo_root / ".git"
    branch = git_output(repo_root, "rev-parse", "--abbrev-ref", "HEAD") or "HEAD"
    upstream = git_output(
        repo_root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"
    )
    status_out = git_output(repo_root, "status", "--porcelain")
    nested = [str(p) for p in find_child_repos(repo_root, include_worktrees=include_worktrees)]

    return {
        "is_repo": True,
        "is_worktree": git_marker.is_file(),
        "repo_path": str(repo_root),
        "branch": branch,
        "upstream": upstream,
        "has_changes": bool(status_out),
        "nested_repos": nested,
        "candidate_repos": [str(repo_root)],
        "message": message,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Resolve the Git repository owning a target path."
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Target file or directory path (default: current directory).",
    )
    parser.add_argument(
        "--include-worktrees",
        action="store_true",
        help="Include Git worktrees (`.git` file) when scanning child repositories.",
    )
    args = parser.parse_args()

    start_dir = resolve_start_dir(Path(args.path))
    if not start_dir.exists():
        payload = {
            "is_repo": False,
            "is_worktree": False,
            "repo_path": None,
            "branch": None,
            "upstream": None,
            "has_changes": False,
            "nested_repos": [],
            "candidate_repos": [],
            "message": f"Target path does not exist: {start_dir}",
        }
        print(json.dumps(payload, separators=(",", ":")))
        return 0

    ancestor = find_ancestor_repo(start_dir)
    if ancestor is not None:
        payload = build_repo_payload(
            ancestor,
            f"Resolved owning git repository from path {start_dir}",
            include_worktrees=args.include_worktrees,
        )
        print(json.dumps(payload, separators=(",", ":")))
        return 0

    children = find_child_repos(start_dir, include_worktrees=args.include_worktrees)
    if not children:
        payload = {
            "is_repo": False,
            "is_worktree": False,
            "repo_path": None,
            "branch": None,
            "upstream": None,
            "has_changes": False,
            "nested_repos": [],
            "candidate_repos": [],
            "message": f"No git repository found in {start_dir} or its parents/subdirectories",
        }
        print(json.dumps(payload, separators=(",", ":")))
        return 0

    if len(children) == 1:
        payload = build_repo_payload(
            children[0],
            f"Resolved single nested git repository under {start_dir}",
            include_worktrees=args.include_worktrees,
        )
        print(json.dumps(payload, separators=(",", ":")))
        return 0

    payload = {
        "is_repo": False,
        "is_worktree": False,
        "repo_path": None,
        "branch": None,
        "upstream": None,
        "has_changes": False,
        "nested_repos": [],
        "candidate_repos": [str(p) for p in children],
        "message": f"Multiple git repositories found under {start_dir}. Specify a path inside the target repository.",
    }
    print(json.dumps(payload, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
