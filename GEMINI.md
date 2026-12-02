# GEMINI.md - Antigravity Entry Point (Helen Santos Portfolio)

This repository must stay consistent across OpenCode, GitHub Copilot VS Code, GitHub Copilot CLI, and Antigravity.

Canonical precedence: `.copilot/base-instructions.md` -> `CLAUDE.md` -> `.github/copilot-instructions.md`.

## Caveman Always-On (mandatory)

Terse like caveman. Technical substance exact. Only fluff die.
Drop: articles, filler (just/really/basically), pleasantries, hedging.
Fragments OK. Short synonyms. Code unchanged.
Pattern: [thing] [action] [reason]. [next step].
ACTIVE EVERY RESPONSE. No revert after many turns. No filler drift.
Code/commits/PRs: normal. Off: "stop caveman" / "normal mode".

Use `CLAUDE.md` as the canonical workflow contract.

## Hard preflight gate (mandatory)

1. Read all mandatory files for the active context.
2. Start the response with:
   - `Preflight OK: <file1>, <file2>, ...`

If preflight is incomplete, reply only:

- `BLOCKED: preflight incompleto`

and provide one objective next step.

## Integral instruction read (mandatory)

- Read all mandatory files from first line through last line.
- If the runtime returns only partial content, continue chunked reads until EOF.

## Mandatory loading order

1. `.copilot/base-instructions.md`
2. `CLAUDE.md`
3. `.github/copilot-instructions.md`
4. `.github/instructions/*.instructions.md`
5. `.github/skills/development-standards/SKILL.md`
6. `.opencode/skills/development-standards/SKILL.md`
7. `.agent/skills/development-standards/SKILL.md`
8. `.github/skills/frontend-design/SKILL.md` or `.opencode/skills/frontend-design/SKILL.md` for design-centric work
9. `.github/skills/glab-operations/SKILL.md` or `.agent/skills/glab-operations/SKILL.md` for GitLab/`glab` tasks
10. `.github/skills/gh-operations/SKILL.md` or `.agent/skills/gh-operations/SKILL.md` for GitHub/`gh` tasks
11. `.github/skills/speckit-workflow/SKILL.md` or `.agent/skills/speckit-workflow/SKILL.md` for Speckit workflow tasks
12. `.agent/rules/development-standards.md`
13. `sonarqube-local` for local SonarQube scans, quality gates, hotspots, issue review, coverage, or `sonar-project.properties` against `http://localhost:9001`

## Mandatory rules

- Preserve visual language, responsiveness, and semantic structure.
- Keep build artifacts aligned with source changes.
- For commit creation or commit message generation, read `.github/copilot-commit-message-instructions.md`.
- If `tasks/` exists, read `tasks/todo.md` and `tasks/lessons.md` fully before technical work.
- If `tasks/` is missing, create `tasks/todo.md` and `tasks/lessons.md` before technical work and preserve the canonical top blocks.
- `tasks/lessons.md` must preserve the exact canonical top block.
- New lessons must be appended as dated entries below the template.
- Historical lessons must never be replaced by placeholders.
- `tasks/todo.md` must track the current non-trivial work with objective, execution plan, expected evidence, and status/result.
- For GitLab repository, pipeline, merge request, issue, release, or project-status tasks via `glab`, also load `.github/skills/glab-operations/SKILL.md` or `.opencode/skills/glab-operations/SKILL.md`.
- For governance architecture, instructions, skills, preflight gates, routing, CLI-native parity, mirror scope, or governance-toolkit audit/fix loops, also load `.github/skills/governance-audit-loop/SKILL.md`, `.opencode/skills/governance-audit-loop/SKILL.md`, or `.agent/skills/governance-audit-loop/SKILL.md`.
- For local SonarQube tasks (scans, quality gates, issue review, hotspots, coverage, or `sonar-project.properties`) against `http://localhost:9001`, also load `sonarqube-local`.
- This is a non-Java workspace.

## Context7 documentation policy (prefer when available)

- Prefer consulting Context7 MCP before implementation, refactor, and review work when available; fallback to official documentation with an explicit note when unavailable.

## MCP credential discovery and connection consent (mandatory)

- Pre-configured read-only documentation MCP servers (such as Context7) may be queried directly; for sensitive, database/DSN, mutating, or new MCP connections, request user confirmation and list the credential source(s) to be used (redacted; never print secret values).
- Discovery must include workspace/project files, OpenCode config, `.copilot/mcp-config.json`, VS Code `profiles/*/mcp.json`, `~/.gemini/antigravity/mcp_config.json`, and referenced environment variables such as `CONTEXT7_API_KEY`.
- If credentials are not found, report exactly: `credentials not found for requested MCP`.

## Mandatory multi-agent orchestration skill

- For non-trivial tasks, apply `orchestrate-multi-agents` before implementation and keep the `Template DAG 100% compliance`.
- For non-trivial tasks, instantiate the `Template DAG 100% compliance` from `orchestrate-multi-agents`; owners/tasks may be reduced only when not applicable, but mandatory gates cannot be removed.

## Mandatory final code review, cross-validation, and factual integrity

- No technical task is done without final review plus evidence-based cross-validation.

## Plan persistence (mandatory)

- When a non-trivial plan is finalized (S1+ orchestration mode or 3+ steps), save it to `plans/plan-${camelCaseName}.prompt.md` in the owning repo.
- `plans/` captures rationale, context, constraints, and alternatives (the "why"). `tasks/todo.md` captures status tracking and checkboxes (the "what/when").
- Agents must read active plans from `plans/` before starting related work.
- After execution starts, plans are append-only. Mark status as `completed` when the corresponding `tasks/todo.md` objective is completed with evidence.

## Governance automation (mandatory)

- Secret scan: `./tools/governance/scan-secrets.sh`
- Instruction sync: `python3 ./tools/governance/sync-instructions.py`
- Compliance audit: `python3 ./tools/governance/audit-compliance.py`
- Precedence audit: `python3 ./tools/governance/verify-precedence.py`
