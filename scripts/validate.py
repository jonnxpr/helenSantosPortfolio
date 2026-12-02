#!/usr/bin/env python3
"""Unified cross-platform validate-fast and validate-full runner for HelenSantosPortfolio."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_step(label: str, cmd: list[str]) -> bool:
    print(f"==> {label}")
    res = subprocess.run(cmd, cwd=ROOT)
    if res.returncode != 0:
        print(f"FAILED: {label} (exit {res.returncode})", file=sys.stderr)
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Run HelenSantosPortfolio validation gates.")
    parser.add_argument(
        "--mode",
        choices=("fast", "full"),
        default="fast",
        help="Validation tier to execute (default: fast).",
    )
    args = parser.parse_args()

    py = sys.executable
    node = shutil.which("node") or "node"
    npm = shutil.which("npm.cmd" if sys.platform == "win32" else "npm") or "npm"

    steps: list[tuple[str, list[str]]] = [
        ("verify-precedence", [py, "tools/governance/verify-precedence.py", "--strict"]),
        ("sync-instructions --check", [py, "tools/governance/sync-instructions.py", "--check"]),
        ("sync-skills --check", [py, "tools/governance/sync-skills.py", "--check"]),
        ("verify-metadata-sync", [node, "scripts/verify-metadata-sync.mjs"]),
    ]

    if args.mode == "full":
        steps.extend(
            [
                ("audit-workspace-baseline", [py, "tools/governance/audit-workspace-baseline.py"]),
                ("audit-compliance --strict", [py, "tools/governance/audit-compliance.py", "--strict"]),
                ("scan-secrets", [py, "tools/governance/scan-secrets.py"]),
                ("npm run build", [npm, "run", "build"]),
            ]
        )

    for label, cmd in steps:
        if not run_step(label, cmd):
            return 1

    print(f"validate-{args.mode} PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
