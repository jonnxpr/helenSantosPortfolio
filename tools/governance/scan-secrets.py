#!/usr/bin/env python3
"""Cross-platform secret scanner wrapper around `gitleaks`.

Fails on detected leaks by default (`--report-only` opts into exit 0 on leaks).
Distinguishes missing scanner (`WARN` / exit 0 locally, exit 2 with `--require-scanner`)
from a verified clean scan (`OK`).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def write_lf(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def is_git_worktree_or_repo(cwd: Path) -> bool:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=cwd,
            capture_output=True,
            text=True,
        )
        return res.returncode == 0
    except OSError:
        return False


def find_gitleaks() -> tuple[list[str] | None, str]:
    direct = shutil.which("gitleaks")
    if direct:
        return [direct], "native"
    if sys.platform == "win32":
        bash = shutil.which("bash")
        if bash:
            probe = subprocess.run(
                [bash, "-lc", "command -v gitleaks >/dev/null 2>&1"],
                capture_output=True,
            )
            if probe.returncode == 0:
                return [bash, "-lc"], "bash-fallback"
    return None, "missing"


def run_gitleaks(launcher: list[str], mode: str, args_list: list[str], cwd: Path) -> int:
    if mode == "bash-fallback":
        quoted = " ".join(f'"{a.replace(chr(34), chr(92) + chr(34))}"' for a in args_list)
        res = subprocess.run([*launcher, f"gitleaks {quoted}"], cwd=cwd)
        return res.returncode
    res = subprocess.run([*launcher, *args_list], cwd=cwd)
    return res.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Run gitleaks secret scan safely.")
    parser.add_argument(
        "--update-baseline",
        action="store_true",
        help="Regenerate .governance/gitleaks-baseline.json",
    )
    parser.add_argument(
        "--fail-on-leaks",
        action="store_true",
        default=True,
        help="Exit non-zero if leaks are detected (default behavior).",
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Do not fail exit code when leaks are detected (report generation only).",
    )
    parser.add_argument(
        "--require-scanner",
        action="store_true",
        help="Fail with exit code 2 if gitleaks is not installed (recommended in CI).",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=Path.cwd(),
        help="Target directory to scan (defaults to current working directory).",
    )
    args = parser.parse_args()

    target = args.source.resolve()
    tasks_dir = target / "tasks"
    gov_dir = target / ".governance"
    tasks_dir.mkdir(parents=True, exist_ok=True)
    gov_dir.mkdir(parents=True, exist_ok=True)

    report = tasks_dir / "secret-scan.sarif"
    baseline = gov_dir / "gitleaks-baseline.json"

    launcher, mode = find_gitleaks()
    if launcher is None:
        msg = "WARN: Secret scan skipped: gitleaks not available in current shell."
        print(msg, file=sys.stderr)
        write_lf(report, "Secret scan skipped: gitleaks not available in current shell.\n")
        return 2 if args.require_scanner else 0

    in_git = is_git_worktree_or_repo(target)
    report_rel = "tasks/secret-scan.sarif"
    baseline_rel = ".governance/gitleaks-baseline.json"

    if args.update_baseline:
        base_args = [
            "detect",
            "--source",
            ".",
            "--redact",
            "--report-format",
            "json",
            "--report-path",
            baseline_rel,
            "--exit-code",
            "0",
        ]
        if not in_git:
            base_args.append("--no-git")
        rc = run_gitleaks(launcher, mode, base_args, target)
        print(f"Updated baseline: {baseline_rel}")
        return rc

    scan_args = [
        "detect",
        "--source",
        ".",
        "--redact",
        "--report-format",
        "sarif",
        "--report-path",
        report_rel,
    ]
    if not in_git:
        scan_args.append("--no-git")
    if args.report_only:
        scan_args.extend(["--exit-code", "0"])
    if baseline.is_file():
        scan_args.extend(["--baseline-path", baseline_rel])

    rc = run_gitleaks(launcher, mode, scan_args, target)
    status = "CLEAN" if rc == 0 else "LEAKS_DETECTED"
    print(f"Status: {status} | Report: {report_rel}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
