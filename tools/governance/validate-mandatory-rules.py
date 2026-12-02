#!/usr/bin/env python3
"""Cross-repo mandatory rules validation orchestrator.

Validates that mandatory governance rules are consistently declared across one
or more target repositories without hardcoding personal repository names or OS
directory layouts.

Discovery modes:
1. Explicit `--repo <path>` (repeatable)
2. `--config <json-path>` (list of paths or `{"repos": [...]}`)
3. `--workspace-root <dir>` (auto-discovers child repositories that contain
   `PRE-FLIGHT.md`, skipping Git worktrees by default unless `--include-worktrees`)
4. Default (no flags): validates `ROOT` (the repository hosting this script)

Usage:
    python tools/governance/validate-mandatory-rules.py [--strict]
    python tools/governance/validate-mandatory-rules.py --workspace-root .. --strict
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "tasks"
OUT = TASKS / "cross-repo-validation-report.md"
HOME = Path.home()

MANDATORY_FILES = [
    "PRE-FLIGHT.md",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".copilot/base-instructions.md",
    ".github/copilot-instructions.md",
]

MANDATORY_MARKERS_SIMPLE = [
    "Preflight OK:",
    "Context7",
    "Template DAG 100% compliance",
    "## Mandatory final code review, cross-validation, and factual integrity",
    "tasks/todo.md",
    "tasks/lessons.md",
]

BLOCKED_MARKERS = (
    "BLOCKED: preflight incompleto",
    "BLOCKED: incomplete preflight",
    "BLOCKED: preflight incomplete",
)

PLAN_MARKERS = [
    "plan-${camelCaseName}.prompt.md",
    "plans/",
    "append-only",
]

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


def read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="ignore")


def write_lf(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def is_git_worktree(repo_path: Path) -> bool:
    git_marker = repo_path / ".git"
    return git_marker.is_file()


def is_governance_repo(repo_path: Path) -> bool:
    return (repo_path / "tools" / "governance" / "audit-self.py").is_file()


def is_product_or_template_repo(repo_path: Path) -> bool:
    return (repo_path / "tools" / "governance" / "audit-compliance.py").is_file()


def discover_repos_in_workspace(
    workspace_root: Path, include_worktrees: bool = False, max_depth: int = 2
) -> dict[str, Path]:
    discovered: dict[str, Path] = {}
    if not workspace_root.is_dir():
        return discovered

    def visit(current: Path, depth: int) -> None:
        if depth > max_depth:
            return
        has_preflight = (current / "PRE-FLIGHT.md").is_file()
        has_git = (current / ".git").exists()
        if has_preflight and (has_git or (current / "AGENTS.md").is_file()):
            if is_git_worktree(current) and not include_worktrees:
                return
            key = current.name
            if key in discovered and discovered[key] != current.resolve():
                key = current.relative_to(workspace_root).as_posix()
            discovered[key] = current.resolve()

        if depth == max_depth:
            return
        try:
            children = sorted(current.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            return
        for child in children:
            if not child.is_dir() or child.name in SKIP_DIRS:
                continue
            visit(child, depth + 1)

    visit(workspace_root.resolve(), 0)
    return discovered


def resolve_target_repos(args: argparse.Namespace) -> tuple[dict[str, Path], list[str]]:
    repos: dict[str, Path] = {}
    skipped: list[str] = []

    if args.config:
        cfg_path = args.config.resolve()
        if not cfg_path.is_file():
            skipped.append(f"config `{cfg_path}`: file does not exist")
        else:
            raw = json.loads(read_text(cfg_path))
            entries = raw.get("repos", raw) if isinstance(raw, dict) else raw
            for item in entries:
                candidate = Path(item).expanduser()
                if not candidate.is_absolute():
                    candidate = (cfg_path.parent / candidate).resolve()
                if candidate.is_dir():
                    repos[candidate.name] = candidate
                else:
                    skipped.append(f"`{item}`: path not present on this machine")

    if args.repo:
        for item in args.repo:
            candidate = Path(item).expanduser().resolve()
            if candidate.is_dir():
                repos[candidate.name] = candidate
            else:
                skipped.append(f"`{item}`: path not present on this machine")

    if args.workspace_root:
        ws = args.workspace_root.expanduser().resolve()
        if not ws.is_dir():
            skipped.append(f"workspace-root `{ws}`: directory does not exist")
        else:
            repos.update(
                discover_repos_in_workspace(ws, include_worktrees=args.include_worktrees)
            )

    if not args.config and not args.repo and not args.workspace_root:
        local_cfg = ROOT / ".governance" / "repos.local.json"
        if local_cfg.is_file():
            raw = json.loads(read_text(local_cfg))
            entries = raw.get("repos", raw) if isinstance(raw, dict) else raw
            for item in entries:
                candidate = Path(item).expanduser()
                if not candidate.is_absolute():
                    candidate = (ROOT / candidate).resolve()
                if candidate.is_dir():
                    repos[candidate.name] = candidate
                else:
                    skipped.append(f"`{item}`: path not present on this machine")
        repos.setdefault(ROOT.name, ROOT.resolve())

    return repos, skipped


def check_mandatory_files(repo_name: str, repo_path: Path) -> list[str]:
    findings = []
    for rel_file in MANDATORY_FILES:
        if not (repo_path / rel_file).is_file():
            findings.append(f"[{repo_name}] Missing mandatory file: {rel_file}")
    return findings


def check_mandatory_markers(repo_name: str, repo_path: Path) -> list[str]:
    findings = []
    agents = repo_path / "AGENTS.md"
    if not agents.is_file():
        return [f"[{repo_name}] AGENTS.md missing — cannot check markers"]
    text = read_text(agents)
    for marker in MANDATORY_MARKERS_SIMPLE:
        if marker not in text:
            findings.append(f"[{repo_name}] AGENTS.md missing marker: {marker}")
    if not any(b in text for b in BLOCKED_MARKERS):
        findings.append(
            f"[{repo_name}] AGENTS.md missing blocked gate marker (`BLOCKED: preflight incompleto` or `BLOCKED: incomplete preflight`)"
        )
    lowered = text.lower()
    if not ("mcp" in lowered and ("user confirmation" in lowered or "explicit consent" in lowered)):
        findings.append(
            f"[{repo_name}] AGENTS.md missing MCP consent contract (`user confirmation` / `explicit consent`)"
        )
    return findings


def check_plan_persistence(repo_name: str, repo_path: Path) -> list[str]:
    findings = []
    agents = repo_path / "AGENTS.md"
    if not agents.is_file():
        return []
    text = read_text(agents)
    for marker in PLAN_MARKERS:
        if marker not in text:
            findings.append(
                f"[{repo_name}] AGENTS.md missing plan persistence marker: {marker}"
            )
    return findings


def check_governance_audit(repo_name: str, repo_path: Path) -> list[str]:
    if is_governance_repo(repo_path) or is_product_or_template_repo(repo_path):
        return []
    return [
        f"[{repo_name}] Missing governance audit script (`tools/governance/audit-compliance.py` or `tools/governance/audit-self.py`)"
    ]


def check_preflight_instructions(repo_name: str, repo_path: Path) -> list[str]:
    findings = []
    preflight = repo_path / ".github" / "instructions" / "preflight.instructions.md"
    gov_repo = is_governance_repo(repo_path)
    if not preflight.is_file():
        if gov_repo:
            findings.append(
                f"[{repo_name}] Missing .github/instructions/preflight.instructions.md"
            )
        return findings
    text = read_text(preflight)
    if "Preflight OK:" not in text:
        findings.append(f"[{repo_name}] preflight.instructions.md missing: Preflight OK:")
    if not any(b in text for b in BLOCKED_MARKERS):
        findings.append(
            f"[{repo_name}] preflight.instructions.md missing blocked gate marker"
        )
    if gov_repo:
        for marker in ("tasks/todo.md", "tasks/lessons.md"):
            if marker not in text:
                findings.append(
                    f"[{repo_name}] preflight.instructions.md missing: {marker}"
                )
    return findings


def check_verify_precedence(repo_name: str, repo_path: Path) -> list[str]:
    if not is_product_or_template_repo(repo_path):
        return []
    script = repo_path / "tools" / "governance" / "verify-precedence.py"
    if not script.is_file():
        return [f"[{repo_name}] Missing tools/governance/verify-precedence.py"]
    return []


def check_gemini_integral_read(repo_name: str, repo_path: Path) -> list[str]:
    findings = []
    gemini = repo_path / "GEMINI.md"
    if not gemini.is_file():
        return findings
    text = read_text(gemini)
    for marker in (
        "Integral instruction read (mandatory)",
        "Read all mandatory files from first line through last line",
    ):
        if marker not in text:
            findings.append(
                f"[{repo_name}] GEMINI.md missing integral read marker: {marker}"
            )
    return findings


def check_subproject_agents(repo_name: str, repo_path: Path) -> list[str]:
    findings = []
    for sub_agents in repo_path.glob("*/AGENTS.md"):
        if sub_agents.parent.name in SKIP_DIRS or sub_agents.parent.name.startswith("."):
            continue
        text = read_text(sub_agents)
        rel_sub = sub_agents.relative_to(repo_path).as_posix()
        if "Preflight OK:" not in text:
            findings.append(f"[{repo_name}] {rel_sub} missing preflight marker: Preflight OK:")
        if not any(b in text for b in BLOCKED_MARKERS):
            findings.append(f"[{repo_name}] {rel_sub} missing blocked gate marker")
    return findings


def check_global_workstation_surfaces() -> list[str]:
    findings = []
    rules_dir = HOME / ".agent" / "rules"
    if not rules_dir.exists():
        findings.append("[global] ~/.agent/rules/ directory does not exist")

    candidates = [
        HOME / ".gemini" / "GEMINI.md",
        HOME / ".gemini" / "antigravity" / "GEMINI.md",
    ]
    gemini_global = next((c for c in candidates if c.is_file()), None)
    if gemini_global is None:
        findings.append(
            "[global] ~/.gemini/GEMINI.md or ~/.gemini/antigravity/GEMINI.md does not exist"
        )
    else:
        text = read_text(gemini_global)
        if "Preflight OK:" not in text:
            findings.append(f"[global] {gemini_global.name} missing marker: Preflight OK:")
        if not any(b in text for b in BLOCKED_MARKERS):
            findings.append(f"[global] {gemini_global.name} missing blocked gate marker")
        if "Integral instruction read (mandatory)" not in text:
            findings.append(
                f"[global] {gemini_global.name} missing marker: Integral instruction read (mandatory)"
            )
    return findings


def run_local_audit(repo_name: str, repo_path: Path) -> list[str]:
    findings = []
    for script_name, extra_args in (
        ("audit-compliance.py", ["--strict"]),
        ("audit-self.py", ["--strict"]),
    ):
        script = repo_path / "tools" / "governance" / script_name
        if not script.is_file():
            continue
        try:
            result = subprocess.run(
                [sys.executable, str(script), *extra_args],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode != 0:
                detail = (result.stdout.strip() or result.stderr.strip()).splitlines()
                summary = detail[0] if detail else f"exit code {result.returncode}"
                findings.append(
                    f"[{repo_name}] {script_name} failed ({summary})"
                )
        except subprocess.TimeoutExpired:
            findings.append(f"[{repo_name}] {script_name} timed out (60s)")
        except Exception as exc:
            findings.append(f"[{repo_name}] {script_name} execution error: {exc}")
    return findings


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cross-repo mandatory rules validation"
    )
    parser.add_argument(
        "--strict", action="store_true", help="Exit with code 1 on any finding or zero matched repos"
    )
    parser.add_argument(
        "--skip-local-audits",
        action="store_true",
        help="Skip running repo-local audit scripts",
    )
    parser.add_argument(
        "--workspace-root",
        type=Path,
        default=None,
        help="Parent directory to scan for repositories containing PRE-FLIGHT.md",
    )
    parser.add_argument(
        "--repo",
        action="append",
        default=[],
        help="Explicit repository root path to validate (may be specified multiple times)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to JSON file listing repository paths (`{\"repos\": [...]}`)",
    )
    parser.add_argument(
        "--include-worktrees",
        action="store_true",
        help="Include Git worktrees (`.git` file) during workspace discovery",
    )
    parser.add_argument(
        "--include-local-env",
        action="store_true",
        help="Also validate workstation-global surfaces (`~/.agent/rules/`, `~/.gemini/GEMINI.md`)",
    )
    args = parser.parse_args()

    repos, skipped_notes = resolve_target_repos(args)
    all_findings: list[str] = []

    for repo_name, repo_path in sorted(repos.items()):
        all_findings.extend(check_mandatory_files(repo_name, repo_path))
        all_findings.extend(check_mandatory_markers(repo_name, repo_path))
        all_findings.extend(check_plan_persistence(repo_name, repo_path))
        all_findings.extend(check_governance_audit(repo_name, repo_path))
        all_findings.extend(check_preflight_instructions(repo_name, repo_path))
        all_findings.extend(check_verify_precedence(repo_name, repo_path))
        all_findings.extend(check_gemini_integral_read(repo_name, repo_path))
        all_findings.extend(check_subproject_agents(repo_name, repo_path))

        if not args.skip_local_audits:
            all_findings.extend(run_local_audit(repo_name, repo_path))

    if args.include_local_env:
        all_findings.extend(check_global_workstation_surfaces())

    active_repos = len(repos)
    status = "PASS"
    if active_repos == 0:
        status = "WARN (no active repositories matched)"
    elif all_findings:
        status = "FAIL"

    lines = [
        "# Cross-Repo Mandatory Rules Validation Report",
        "",
        f"- Status: **{status}**",
        f"- Active repositories checked: **{active_repos}**",
        f"- Skipped targets: **{len(skipped_notes)}**",
        f"- Total findings: **{len(all_findings)}**",
        "",
    ]

    if repos:
        lines.append("## Checked repositories")
        lines.append("")
        for repo_name in sorted(repos.keys()):
            lines.append(f"- `{repo_name}`")
        lines.append("")

    if skipped_notes:
        lines.append("## Skipped targets")
        lines.append("")
        for note in skipped_notes:
            lines.append(f"- {note}")
        lines.append("")

    if active_repos == 0:
        lines.append(
            "WARNING: Zero active repositories were matched. Verification is incomplete."
        )
    elif all_findings:
        lines.append("## Findings")
        lines.append("")
        for finding in all_findings:
            lines.append(f"- {finding}")
    else:
        lines.append(
            f"All mandatory rules validated successfully across {active_repos} active repository(ies)."
        )

    write_lf(OUT, "\n".join(lines) + "\n")
    print(f"Status: {status}")
    print(f"Active repositories: {active_repos}")
    print(f"Findings: {len(all_findings)}")
    print(f"Report: {OUT}")

    if active_repos == 0:
        sys.exit(1 if args.strict else 2)
    if args.strict and all_findings:
        sys.exit(1)


if __name__ == "__main__":
    main()
