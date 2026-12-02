#!/usr/bin/env python3
"""Repository governance compliance audit.

Validates mandatory instruction contracts, skill frontmatter, dynamic skill
routing, multi-tool skill mirror parity, reference integrity, portability
(no leaked machine-specific user paths), and tasks governance templates.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "tasks"
OUT = TASKS / "compliance-report.md"

GATE = "## Mandatory final code review, cross-validation, and factual integrity"
ORCH = "## Mandatory multi-agent orchestration skill"
DAG = "Template DAG 100% compliance"
PREFLIGHT_OK = "Preflight OK:"
PREFLIGHT_BLOCKS = (
    "BLOCKED: preflight incompleto",
    "BLOCKED: incomplete preflight",
    "BLOCKED: preflight incomplete",
)
CONTEXT7 = "Context7"
COPILOT_CLI = "Copilot CLI"
COPILOT_SKILLS = ".github/skills/"
COPILOT_GLOBAL_SKILLS = "~/.copilot/skills/"
MCP_COPILOT_CONFIG = ".copilot/mcp-config.json"
MCP_GEMINI_CONFIG = ".gemini/antigravity/mcp_config.json"
MCP_PROFILE_CONFIG = "profiles/*/mcp.json"
TASKS_READ_1 = "tasks/todo.md"
TASKS_READ_2 = "tasks/lessons.md"

LESSONS_TEMPLATES = (
    (
        "# Lessons Learned\n\n"
        "Registre aqui licoes apos correcoes explicitas do usuario para evitar repeticao de erros.\n\n"
        "- Data:\n"
        "- Contexto:\n"
        "- Correcao recebida:\n"
        "- Regra preventiva:\n"
        "- Como validar na proxima vez:\n"
    ),
    (
        "# Lessons Learned\n\n"
        "Log lessons here after explicit user corrections to avoid repeating mistakes.\n\n"
        "- Date:\n"
        "- Context:\n"
        "- Correction received:\n"
        "- Preventive rule:\n"
        "- How to validate next time:\n"
    ),
)

TODO_TEMPLATES = (
    (
        "# Task Plan\n\n"
        "Registre aqui as tarefas nao triviais em execucao neste repositorio ou workspace.\n\n"
        "- Objetivo:\n"
        "- Plano de execucao:\n"
        "- Evidencias esperadas:\n"
        "- Status/Resultado:\n"
    ),
    (
        "# Task Plan\n\n"
        "Log non-trivial tasks being executed in this repository or workspace here.\n\n"
        "- Objective:\n"
        "- Execution plan:\n"
        "- Expected evidence:\n"
        "- Status/Result:\n"
    ),
)

TASKS_PLACEHOLDERS = {
    "# Lessons\n",
    "# Todo\n",
    "# TODO\n",
    "Use este arquivo para tarefas nao triviais",
    "## Template",
    "- Nenhuma licao registrada ainda.",
    "- No lessons recorded yet.",
}

COMMIT_POLICY = ".github/copilot-commit-message-instructions.md"
JDK_ENV = "jdk-env.ps1"
JAVA_VERSION = "java -version"
GRADLE_WRAPPER = "gradlew-jdk.ps1"
MAVEN_WRAPPER = "mvn-jdk.ps1"

GOVERNANCE_REGISTRY_FILE = "docs/ownership-registry.md"
GOVERNANCE_REGISTRY_MARKERS = [
    "Advisory only",
    "ecosystem:",
    "hub_path:",
    "governance_repo:",
]

MANDATORY_PATTERNS = [
    "**/PRE-FLIGHT.md",
    "**/AGENTS.md",
    "**/CLAUDE.md",
    "**/GEMINI.md",
    "**/.copilot/base-instructions.md",
    "**/.github/copilot-instructions.md",
    "**/.github/instructions/*.instructions.md",
    "**/.agent/rules/*.md",
    "**/.agent/skills/*/SKILL.md",
    "**/.github/skills/*/SKILL.md",
    "**/.opencode/skills/*/SKILL.md",
    "**/*.code-workspace",
]

REFERENCE_PATTERNS = [
    "**/*.code-workspace",
    "**/opencode.json",
    "**/.vscode/settings.json",
]

PORTABILITY_PATTERNS = [
    "PRE-FLIGHT.md",
    "PRE-FLIGHT-PROMPT.md",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "README.md",
    "opencode.json",
    ".copilot/**/*.md",
    ".github/**/*.md",
    ".github/**/*.yml",
    ".github/**/*.yaml",
    ".agent/**/*.md",
    ".opencode/**/*.md",
    ".cursor/**/*.mdc",
    "docs/**/*.md",
    "scripts/**/*",
    "tools/governance/**/*",
]

MACHINE_PATH_REGEXES = [
    re.compile(r"/home/(?!(?:user|username|dev|developer|example)\b)[a-zA-Z0-9._-]+/"),
    re.compile(r"/media/(?!(?:user|username|disk|drive|example)\b)[a-zA-Z0-9._-]+/"),
    re.compile(r"/Users/(?!(?:user|username|dev|developer|example)\b)[a-zA-Z0-9._-]+/"),
    re.compile(
        r"[A-Za-z]:[/\\]Users[/\\](?!(?:user|username|dev|developer|example|\.\.\.)\b)[a-zA-Z0-9._-]+[/\\]"
    ),
]


def is_ignored(path: Path) -> bool:
    value = path.as_posix().lower()
    ignored_segments = (
        "/.git/",
        "/.history/",
        "/.stryker-tmp/",
        "/node_modules/",
        "/__pycache__/",
        "/bin/",
        "/dist/",
        "/build/",
        "/target/",
    )
    if any(seg in value for seg in ignored_segments):
        return True
    return value.startswith((".git/", ".history/", ".stryker-tmp/", "node_modules/", "bin/"))


def collect(patterns: list[str]) -> list[Path]:
    files: set[Path] = set()
    for pattern in patterns:
        for path in ROOT.glob(pattern):
            if path.is_file() and not is_ignored(path):
                files.add(path)
    return sorted(files)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def write_lf(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def add_finding(bucket: dict, category: str, path: Path, reason: str, fix: str) -> None:
    bucket.setdefault(category, []).append(
        {
            "path": rel(path),
            "reason": reason,
            "fix": fix,
        }
    )


def extract_quoted_path_candidates(text: str) -> list[str]:
    out: list[str] = []
    ext_pattern = r"(?:md|json|sh|ps1|py|bat|cmd|mjs|cjs)"
    for match in re.finditer(rf'["\']([^"\']+\.{ext_pattern})["\']', text, re.I):
        raw = match.group(1).strip()
        if (
            not raw
            or "://" in raw
            or raw.startswith(("<", "${", "%", "~", "{env:"))
            or "*" in raw
            or "..." in raw
        ):
            continue
        lowered = raw.lower()
        is_explicit_path = raw.startswith(("./", "../", "/")) or bool(
            re.match(r"^[A-Za-z]:[/\\]", raw)
        )
        is_known_surface = any(
            token in lowered
            for token in (
                ".copilot/",
                ".github/",
                ".agent/",
                ".opencode/",
                ".vscode/",
                "pre-flight.md",
                "agents.md",
                "gemini.md",
                "claude.md",
                "copilot-instructions.md",
                "opencode.json",
                "skill.md",
            )
        )
        if is_explicit_path or is_known_surface:
            out.append(raw)
    return out


def resolve_candidate(base: Path, candidate: str) -> Path:
    normalized = candidate.replace("\\", "/")
    if normalized.startswith("./"):
        return (base / normalized[2:]).resolve()
    if normalized.startswith("../"):
        return (base / normalized).resolve()
    if re.match(r"^[A-Za-z]:/", normalized):
        return Path(normalized)
    if normalized.startswith("/"):
        return Path(normalized)
    return (base / normalized).resolve()


def check_reference_integrity(reference_files: list[Path], findings: dict) -> None:
    for file_path in reference_files:
        text = read_text(file_path)
        base = (
            file_path.parent.parent
            if file_path.as_posix().endswith(".vscode/settings.json")
            else file_path.parent
        )
        for candidate in extract_quoted_path_candidates(text):
            target = resolve_candidate(base, candidate)
            if not target.exists():
                add_finding(
                    findings,
                    "broken_refs",
                    file_path,
                    f"Referenced path does not exist: {candidate}",
                    "Fix or remove stale/non-portable path reference in workspace or tool config.",
                )


def has_preflight_block_marker(text: str) -> bool:
    return any(marker in text for marker in PREFLIGHT_BLOCKS)


def has_mcp_consent_contract(text: str) -> bool:
    lowered = text.lower()
    has_consent = (
        "user confirmation" in lowered
        or "explicit consent" in lowered
        or "confirmacao explicita" in lowered
    )
    has_redaction = "never print secret" in lowered or "redacted" in lowered
    return "mcp" in lowered and has_consent and has_redaction


def check_core_contracts(files: list[Path], findings: dict) -> None:
    root_core = {
        (ROOT / "PRE-FLIGHT.md").resolve(),
        (ROOT / "AGENTS.md").resolve(),
        (ROOT / "GEMINI.md").resolve(),
        (ROOT / "CLAUDE.md").resolve(),
        (ROOT / ".copilot" / "base-instructions.md").resolve(),
        (ROOT / ".github" / "copilot-instructions.md").resolve(),
    }
    root_names = {
        "pre-flight.md",
        "agents.md",
        "gemini.md",
        "claude.md",
        "base-instructions.md",
        "copilot-instructions.md",
    }

    commit_policy_file = ROOT / COMMIT_POLICY
    if not commit_policy_file.is_file():
        add_finding(
            findings,
            "missing_commit_policy",
            commit_policy_file,
            f"Commit policy file `{COMMIT_POLICY}` is missing on disk.",
            f"Create `{COMMIT_POLICY}` with the repository commit-message policy.",
        )

    for file_path in files:
        if file_path.suffix != ".md":
            continue
        text = read_text(file_path)
        is_root_core = file_path.resolve() in root_core
        name = file_path.name.lower()

        if GATE not in text:
            add_finding(
                findings,
                "missing_final_gate",
                file_path,
                "Missing mandatory final code review/cross-validation section.",
                f"Add section header: `{GATE}` with the canonical policy block.",
            )

        if is_root_core and name in root_names and ORCH not in text:
            add_finding(
                findings,
                "missing_orchestration",
                file_path,
                "Missing mandatory multi-agent orchestration section.",
                f"Add section `{ORCH}` including DAG requirement.",
            )

        if ORCH in text and DAG not in text:
            add_finding(
                findings,
                "missing_dag_reference",
                file_path,
                "Orchestration section exists but DAG requirement is missing.",
                f"Include `{DAG}` in the orchestration section.",
            )

        if file_path.name == "SKILL.md":
            match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
            if (
                not match
                or "name:" not in match.group(1)
                or "description:" not in match.group(1)
            ):
                add_finding(
                    findings,
                    "skill_frontmatter",
                    file_path,
                    "Skill file missing YAML frontmatter name/description.",
                    "Add YAML frontmatter with at least `name:` and `description:`.",
                )
            else:
                name_match = re.search(r"^name:\s*(.+)$", match.group(1), re.M)
                declared_name = name_match.group(1).strip().strip("\"'") if name_match else ""
                expected_name = file_path.parent.name
                if declared_name and declared_name != expected_name:
                    add_finding(
                        findings,
                        "skill_frontmatter",
                        file_path,
                        f"Skill frontmatter name `{declared_name}` does not match folder `{expected_name}`.",
                        f"Align YAML frontmatter `name: {expected_name}` with its folder name.",
                    )

        if is_root_core and name in {
            "pre-flight.md",
            "agents.md",
            "gemini.md",
            "copilot-instructions.md",
        }:
            if PREFLIGHT_OK not in text or not has_preflight_block_marker(text):
                add_finding(
                    findings,
                    "missing_preflight_gate",
                    file_path,
                    "Hard preflight gate strings are incomplete.",
                    "Ensure `Preflight OK:` and `BLOCKED: preflight incompleto` (or `BLOCKED: incomplete preflight`) are present.",
                )

        if (
            is_root_core
            and name in {"pre-flight.md", "agents.md", "gemini.md"}
            and COMMIT_POLICY not in text
        ):
            add_finding(
                findings,
                "missing_commit_policy",
                file_path,
                "Mandatory commit-message instruction reference is missing.",
                f"Add explicit mandatory reference to `{COMMIT_POLICY}`.",
            )

        if is_root_core and name in root_names:
            if CONTEXT7 not in text:
                add_finding(
                    findings,
                    "missing_context7_policy",
                    file_path,
                    "Context7 policy reference is missing.",
                    "Add Context7 consultation policy (prefer when available, with official-docs fallback).",
                )
            if not has_mcp_consent_contract(text):
                add_finding(
                    findings,
                    "missing_mcp_consent",
                    file_path,
                    "MCP credential consent/redaction contract is missing.",
                    "Document explicit user confirmation for sensitive/mutating/new MCP connections and redaction of secrets.",
                )
            if (
                MCP_COPILOT_CONFIG not in text
                or MCP_GEMINI_CONFIG not in text
                or MCP_PROFILE_CONFIG not in text
            ):
                add_finding(
                    findings,
                    "incomplete_mcp_search",
                    file_path,
                    "MCP discovery order does not cover Copilot config, Antigravity MCP config, and VS Code profile MCP files.",
                    "Include .copilot/mcp-config.json, ~/.gemini/antigravity/mcp_config.json, and profiles/*/mcp.json in discovery rules.",
                )
            if COPILOT_CLI not in text:
                add_finding(
                    findings,
                    "missing_copilot_cli_contract",
                    file_path,
                    "Copilot CLI is not explicitly modeled as a first-class tool.",
                    "Mention GitHub Copilot CLI alongside OpenCode, Copilot VS Code, Claude Code, and Antigravity.",
                )

        if is_root_core and name in {
            "pre-flight.md",
            "agents.md",
            "gemini.md",
            "copilot-instructions.md",
            "base-instructions.md",
        }:
            if COPILOT_SKILLS not in text:
                add_finding(
                    findings,
                    "missing_copilot_cli_skill_layer",
                    file_path,
                    "Copilot CLI local skill layer is missing from the instruction contract.",
                    "Reference `.github/skills/*/SKILL.md` as the Copilot CLI local skill layer.",
                )

        if is_root_core and name in {"pre-flight.md", "claude.md"}:
            has_read = TASKS_READ_1 in text and TASKS_READ_2 in text
            has_create = (
                "tasks/" in text
                and "missing" in text.lower()
                and "create" in text.lower()
            )
            if not has_read or not has_create:
                add_finding(
                    findings,
                    "missing_tasks_governance",
                    file_path,
                    "Tasks governance (read/create tasks files) is incomplete.",
                    "Include mandatory read + create-if-missing policy for tasks/todo.md and tasks/lessons.md.",
                )


def check_tasks_files(findings: dict) -> None:
    checks = [
        (TASKS / "lessons.md", LESSONS_TEMPLATES, "tasks_lessons_template_drift"),
        (TASKS / "todo.md", TODO_TEMPLATES, "tasks_todo_template_drift"),
    ]
    for path, templates, category in checks:
        if not path.exists():
            add_finding(
                findings,
                category,
                path,
                "Tasks governance file is missing.",
                "Create the file with the canonical top block (pt-BR or en) before adding entries.",
            )
            continue
        text = read_text(path).replace("\r\n", "\n")
        if not any(text.startswith(tpl) for tpl in templates):
            add_finding(
                findings,
                category,
                path,
                "Tasks governance file does not preserve the canonical top block (pt-BR or en).",
                "Restore the exact canonical top block and keep historical content only below it.",
            )
        for placeholder in TASKS_PLACEHOLDERS:
            if placeholder in text:
                add_finding(
                    findings,
                    "tasks_placeholder_content",
                    path,
                    f"Tasks governance file still contains placeholder content: {placeholder.strip()}",
                    "Remove placeholder text and keep only the canonical template plus real history or active work.",
                )
                break


def discover_local_skill_names() -> set[str]:
    names: set[str] = set()
    for folder in (".agent/skills", ".github/skills", ".opencode/skills", ".claude/skills"):
        base = ROOT / folder
        if not base.is_dir():
            continue
        for skill_file in base.glob("*/SKILL.md"):
            if not is_ignored(skill_file):
                names.add(skill_file.parent.name)
    return names


def skill_matches_routing_text(skill_name: str, text: str) -> bool:
    if skill_name in text:
        return True
    if "-" in skill_name:
        prefix = skill_name.split("-", 1)[0]
        if f"{prefix}-*" in text:
            return True
    return False


def check_skill_routing(findings: dict) -> None:
    routing_files = [
        path
        for path in (
            ROOT / "PRE-FLIGHT.md",
            ROOT / "AGENTS.md",
            ROOT / "CLAUDE.md",
            ROOT / "GEMINI.md",
            ROOT / ".github" / "copilot-instructions.md",
        )
        if path.is_file()
    ]
    routing_texts = [read_text(path) for path in routing_files]
    for skill_name in sorted(discover_local_skill_names()):
        if not any(skill_matches_routing_text(skill_name, txt) for txt in routing_texts):
            add_finding(
                findings,
                "missing_skill_routing",
                ROOT / "AGENTS.md",
                f"Local skill `{skill_name}` exists on disk without routing mention in core instruction files.",
                f"Reference `{skill_name}` (or its `<family>-*` glob) in AGENTS.md / PRE-FLIGHT.md / CLAUDE.md.",
            )


def normalize_skill_content(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).strip()


def check_copilot_cli_skill_mirrors(findings: dict) -> None:
    skill_names = discover_local_skill_names()
    if not skill_names:
        return

    candidate_trees = [
        (".github/skills", ROOT / ".github" / "skills"),
        (".opencode/skills", ROOT / ".opencode" / "skills"),
    ]
    if (ROOT / ".agent").exists():
        candidate_trees.append((".agent/skills", ROOT / ".agent" / "skills"))

    for name in sorted(skill_names):
        present: dict[str, Path] = {}
        for label, tree_root in candidate_trees:
            target = tree_root / name / "SKILL.md"
            if not target.is_file():
                add_finding(
                    findings,
                    "missing_copilot_cli_skill_mirror",
                    tree_root,
                    f"Missing local skill mirror for `{name}` under `{label}/`.",
                    f"Run `python tools/governance/sync-skills.py` or create `{label}/{name}/SKILL.md`.",
                )
            else:
                present[label] = target

        if len(present) > 1:
            normalized_map = {
                label: normalize_skill_content(read_text(path))
                for label, path in present.items()
            }
            unique_contents = set(normalized_map.values())
            if len(unique_contents) > 1:
                labels_str = ", ".join(sorted(present.keys()))
                first_path = next(iter(present.values()))
                add_finding(
                    findings,
                    "skill_mirror_content_drift",
                    first_path,
                    f"Skill `{name}` content differs across local mirrors ({labels_str}).",
                    "Synchronize skill mirrors with `python tools/governance/sync-skills.py`.",
                )

        if name == "orchestrate-multi-agents" and present:
            sample_path = next(iter(present.values()))
            if DAG not in read_text(sample_path):
                add_finding(
                    findings,
                    "missing_dag_reference",
                    sample_path,
                    f"`orchestrate-multi-agents` skill does not define `{DAG}` required by root instructions.",
                    f"Include the `{DAG}` template section inside `orchestrate-multi-agents/SKILL.md`.",
                )


def check_java_multi_agent_contract(findings: dict) -> None:
    has_gradle = (ROOT / "scripts" / GRADLE_WRAPPER).exists()
    has_maven = (ROOT / "scripts" / MAVEN_WRAPPER).exists()
    if not (has_gradle or has_maven):
        return
    expected_wrapper = GRADLE_WRAPPER if has_gradle else MAVEN_WRAPPER
    required_files = [
        ROOT / "PRE-FLIGHT.md",
        ROOT / "AGENTS.md",
        ROOT / "GEMINI.md",
        ROOT / ".github" / "copilot-instructions.md",
        ROOT / ".agent" / "skills" / "orchestrate-multi-agents" / "SKILL.md",
        ROOT / ".opencode" / "skills" / "orchestrate-multi-agents" / "SKILL.md",
        ROOT / ".github" / "skills" / "orchestrate-multi-agents" / "SKILL.md",
    ]
    for path in required_files:
        if not path.exists():
            continue
        text = read_text(path)
        if (
            JDK_ENV not in text
            or JAVA_VERSION not in text
            or expected_wrapper not in text
        ):
            add_finding(
                findings,
                "missing_java_multi_agent_runtime",
                path,
                "Java multi-agent runtime contract is incomplete.",
                f"Add explicit same-shell JDK selection with `{JDK_ENV}`, `{JAVA_VERSION}`, and `{expected_wrapper}`.",
            )


def check_portability_leaks(findings: dict, include_history: bool = False) -> None:
    patterns = list(PORTABILITY_PATTERNS)
    if include_history:
        patterns.extend(["tasks/*.md", "plans/*.md"])
    for file_path in collect(patterns):
        if file_path.name.endswith("-report.md"):
            continue
        text = read_text(file_path)
        for regex in MACHINE_PATH_REGEXES:
            match = regex.search(text)
            if match:
                snippet = match.group(0)
                add_finding(
                    findings,
                    "machine_path_leak",
                    file_path,
                    f"Hardcoded machine/user-specific path detected: `{snippet}`",
                    "Replace hardcoded user/mount paths with workspace-relative paths, `~`, `$HOME`, or `<workspace-root>` placeholders.",
                )
                break


def check_global_copilot_cli_skills(findings: dict) -> None:
    home = Path.home()
    opencode_root = home / ".config" / "opencode" / "skills"
    copilot_root = home / ".copilot" / "skills"
    required = {"development-standards", "code-review", "orchestrate-multi-agents"}
    if (opencode_root / "frontend-design" / "SKILL.md").exists():
        required.add("frontend-design")
    for name in sorted(required):
        if not (copilot_root / name / "SKILL.md").exists():
            add_finding(
                findings,
                "missing_global_copilot_cli_skill",
                ROOT / "tools" / "governance" / "audit-compliance.py",
                f"Missing global Copilot CLI skill `{name}` under `~/.copilot/skills/`.",
                f"Create `{COPILOT_GLOBAL_SKILLS}{name}/SKILL.md` aligned with the global fallback skill architecture.",
            )


def check_user_mcp_runtime(findings: dict) -> None:
    home = Path.home()
    appdata = Path(os.environ["APPDATA"]) if os.environ.get("APPDATA") else None
    runtime_targets = [
        home / ".config" / "opencode" / "opencode.json",
        home / ".copilot" / "mcp-config.json",
        home / ".gemini" / "antigravity" / "mcp_config.json",
    ]
    if appdata:
        runtime_targets.extend(
            [
                appdata / "Code" / "User" / "mcp.json",
                appdata / "Antigravity" / "User" / "mcp.json",
            ]
        )
        profiles_root = appdata / "Code" / "User" / "profiles"
        if profiles_root.exists():
            runtime_targets.extend(sorted(profiles_root.glob("*/mcp.json")))
    found_context7 = False
    for path in runtime_targets:
        if path.exists():
            text = read_text(path)
            if "context7" in text.lower():
                found_context7 = True
                break
    if not found_context7:
        add_finding(
            findings,
            "missing_context7_runtime_config",
            ROOT / "tools" / "governance" / "audit-compliance.py",
            "Context7 runtime configuration was not found in user/global MCP configs.",
            "Configure Context7 in OpenCode, Copilot, or Antigravity MCP config files when available.",
        )


def check_governance_registries(findings: dict, workspace_root: Path | None = None) -> None:
    scan_root = workspace_root or ROOT.parent
    if not scan_root.is_dir():
        return
    for gov_path in sorted(scan_root.glob("*-governance")):
        if not gov_path.is_dir():
            continue
        if not (gov_path / "tools" / "governance" / "audit-self.py").is_file():
            continue
        registry = gov_path / GOVERNANCE_REGISTRY_FILE
        if not registry.is_file():
            add_finding(
                findings,
                "missing_governance_registry",
                registry,
                f"Governance repo `{gov_path.name}` is missing `{GOVERNANCE_REGISTRY_FILE}`.",
                f"Create `{GOVERNANCE_REGISTRY_FILE}` following docs/ownership-registry-spec.md.",
            )
            continue
        text = read_text(registry)
        missing = [m for m in GOVERNANCE_REGISTRY_MARKERS if m not in text]
        if missing:
            add_finding(
                findings,
                "governance_registry_schema_incomplete",
                registry,
                f"Registry in `{gov_path.name}` is missing required markers: {', '.join(missing)}.",
                "Update the registry to include all required markers per docs/ownership-registry-spec.md.",
            )


def count_findings(findings: dict, keys: set[str]) -> int:
    return sum(len(findings.get(key, [])) for key in keys)


def score_from_findings(findings: dict) -> tuple[int, int, int, int]:
    critical_keys = {
        "missing_preflight_gate",
        "skill_frontmatter",
        "broken_refs",
        "missing_commit_policy",
        "machine_path_leak",
    }
    major_keys = {
        "missing_final_gate",
        "missing_orchestration",
        "missing_dag_reference",
        "missing_context7_policy",
        "missing_tasks_governance",
        "missing_mcp_consent",
        "missing_skill_routing",
        "incomplete_mcp_search",
        "missing_java_multi_agent_runtime",
        "missing_context7_runtime_config",
        "missing_copilot_cli_contract",
        "missing_copilot_cli_skill_layer",
        "missing_copilot_cli_skill_mirror",
        "skill_mirror_content_drift",
        "missing_global_copilot_cli_skill",
        "tasks_lessons_template_drift",
        "tasks_todo_template_drift",
        "tasks_placeholder_content",
        "missing_governance_registry",
        "governance_registry_schema_incomplete",
    }
    critical = count_findings(findings, critical_keys)
    major = count_findings(findings, major_keys)
    minor = 0
    if critical == 0 and major == 0 and minor == 0:
        return 100, critical, major, minor
    score = max(0, 100 - (critical * 12 + major * 5 + minor * 2))
    if critical > 0 and score == 100:
        score = 99
    return score, critical, major, minor


def emit_report(files_checked: int, findings: dict, score_tuple: tuple[int, int, int, int]) -> int:
    score, critical, major, minor = score_tuple
    lines = [
        "# Compliance Report",
        "",
        f"- Score: **{score}/100**",
        f"- Files checked: **{files_checked}**",
        f"- Critical findings: **{critical}**",
        f"- Major findings: **{major}**",
        f"- Minor findings: **{minor}**",
        "",
        "## Detailed Findings",
        "",
    ]
    if not any(findings.values()):
        lines.append("- No findings detected.")
    else:
        ordered = [
            "missing_preflight_gate",
            "missing_commit_policy",
            "skill_frontmatter",
            "broken_refs",
            "machine_path_leak",
            "missing_final_gate",
            "missing_orchestration",
            "missing_dag_reference",
            "missing_context7_policy",
            "missing_tasks_governance",
            "missing_mcp_consent",
            "incomplete_mcp_search",
            "missing_copilot_cli_contract",
            "missing_copilot_cli_skill_layer",
            "missing_copilot_cli_skill_mirror",
            "skill_mirror_content_drift",
            "missing_global_copilot_cli_skill",
            "tasks_lessons_template_drift",
            "tasks_todo_template_drift",
            "tasks_placeholder_content",
            "missing_java_multi_agent_runtime",
            "missing_context7_runtime_config",
            "missing_skill_routing",
            "missing_governance_registry",
            "governance_registry_schema_incomplete",
        ]
        for category in ordered:
            items = findings.get(category, [])
            if not items:
                continue
            lines.append(f"### {category}")
            for item in items:
                lines.append(
                    f"- `{item['path']}` - {item['reason']} | Suggested fix: {item['fix']}"
                )
            lines.append("")
    write_lf(OUT, "\n".join(lines) + "\n")
    return score


def main() -> None:
    parser = argparse.ArgumentParser(description="Governance compliance audit")
    parser.add_argument(
        "--strict", action="store_true", help="Exit with code 1 when any finding exists"
    )
    parser.add_argument(
        "--include-local-env",
        action="store_true",
        help="Include workstation-specific checks for user-global skills, MCP runtime configs, and sibling registries.",
    )
    parser.add_argument(
        "--check-history-paths",
        action="store_true",
        help="Also scan tasks/ and plans/ for machine-specific path leaks.",
    )
    parser.add_argument(
        "--workspace-root",
        type=Path,
        default=None,
        help="Optional parent workspace directory for sibling governance registry checks.",
    )
    args = parser.parse_args()

    files = collect(MANDATORY_PATTERNS)
    references = collect(REFERENCE_PATTERNS)
    findings: dict = {}

    check_core_contracts(files, findings)
    check_reference_integrity(references, findings)
    check_portability_leaks(findings, include_history=args.check_history_paths)
    check_skill_routing(findings)
    check_java_multi_agent_contract(findings)
    check_copilot_cli_skill_mirrors(findings)
    if args.include_local_env:
        check_global_copilot_cli_skills(findings)
        check_user_mcp_runtime(findings)
        check_governance_registries(findings, workspace_root=args.workspace_root)
    check_tasks_files(findings)

    score_tuple = score_from_findings(findings)
    score = emit_report(len(files), findings, score_tuple)
    print(score)

    if args.strict and any(findings.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
