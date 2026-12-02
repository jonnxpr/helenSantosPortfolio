# CLAUDE.md - Canonical Workflow (Helen Santos Portfolio)

Shared workflow for GitHub Copilot VS Code, GitHub Copilot CLI, OpenCode, and Antigravity.

Canonical precedence: `.copilot/base-instructions.md` -> `CLAUDE.md` -> `.github/copilot-instructions.md`.

> Gate: see PRE-FLIGHT.md — begin each response with `Preflight OK: ...` or `BLOCKED: preflight incompleto`

## Mandatory loading order

1. `.copilot/base-instructions.md`
2. `CLAUDE.md`
3. `.github/copilot-instructions.md`
4. `.github/instructions/*.instructions.md`
5. `.github/skills/development-standards/SKILL.md`
6. `.opencode/skills/development-standards/SKILL.md`
7. `.agent/skills/development-standards/SKILL.md`
8. `.agent/rules/development-standards.md`
9. `.github/skills/code-review/SKILL.md` or `.agent/skills/code-review/SKILL.md` when reviewing
10. `.github/skills/gh-operations/SKILL.md` or `.opencode/skills/gh-operations/SKILL.md` when handling GitHub/`gh` tasks
11. `.github/skills/glab-operations/SKILL.md` or `.opencode/skills/glab-operations/SKILL.md` when handling GitLab/`glab` tasks
12. `.github/skills/testing-standards/SKILL.md` or `.opencode/skills/testing-standards/SKILL.md` when handling testing tasks

## Workflow orchestration

- Plan first for non-trivial work.
- Re-plan immediately when evidence changes.
- Prefer root-cause fixes and minimal impact.
- Verify before done, especially on desktop and mobile for UI work.

## Task management

- If `tasks/` exists, read `tasks/todo.md` and `tasks/lessons.md` before technical work.
- If `tasks/` is missing, create `tasks/todo.md` and `tasks/lessons.md` before technical work and preserve the canonical top blocks.
- Keep the plan updated during execution.
- `tasks/lessons.md` must preserve the exact canonical top block.
- New lessons must be appended as dated entries below the template.
- Historical lessons must never be replaced by placeholders.
- `tasks/todo.md` must track the current non-trivial work with objective, execution plan, expected evidence, and status/result.

## Plan persistence (mandatory)

- When a non-trivial plan is finalized (S1+ orchestration mode or 3+ steps), save it to `plans/plan-${camelCaseName}.prompt.md` in the owning repo.
- `plans/` captures rationale, context, constraints, and alternatives (the "why"). `tasks/todo.md` captures status tracking and checkboxes (the "what/when").
- Agents must read active plans from `plans/` before starting related work.
- After execution starts, plans are append-only. Mark status as `completed` when the corresponding `tasks/todo.md` objective is completed with evidence.

## Workspace technical context

- Static single-page site for Helen Santos with HTML, CSS, and vanilla JS modules.
- `data/*.json` files are the dynamic data sources.
- `npm run build` is the canonical verification for asset changes.

## Git repository context (mandatory)

- This workspace root is a git repository.
- If a task ever targets a nested repo instead, resolve it before git operations.

## Shared governance repository (mandatory context)

- Long-lived shared governance memory, reusable templates, and rollout notes now have a sibling repository: `../helen-santos-portfolio-governance`.
- This primary repository remains authoritative for product code, content, and repo-local AI assets.

## Integral instruction read (mandatory)

- Read all mandatory files from first line through last line.
- If the runtime returns only partial content, continue chunked reads until EOF.

## Commit-message rule (mandatory)

- Apply `.github/copilot-commit-message-instructions.md` for all commits.
- Use Conventional Commits format with PT-BR content.

## Context7 documentation policy (prefer when available)

- Prefer consulting Context7 MCP before implementation, refactor, and review work when available; fallback to official documentation with an explicit note when unavailable.

## Speckit safe parity (mandatory)

- Keep Speckit writes inside this repository only.
- Use repo-local `.specify/`, `specs/`, and `.opencode/commands/` surfaces.
- Do not let Speckit automation rewrite home-dir configs or unrelated governance files.

## MCP credential discovery and connection consent (mandatory)

- Pre-configured read-only documentation MCP servers (such as Context7) may be queried directly; for sensitive, database/DSN, mutating, or new MCP connections, request user confirmation and list the credential source(s) to be used (redacted; never print secret values).
- Discovery must include workspace/project files, OpenCode config, `.copilot/mcp-config.json`, VS Code `profiles/*/mcp.json`, `~/.gemini/antigravity/mcp_config.json`, and referenced environment variables such as `CONTEXT7_API_KEY`.
- If credentials are not found, report exactly: `credentials not found for requested MCP`.

## Mandatory multi-agent orchestration skill

- For non-trivial tasks, apply `orchestrate-multi-agents` before implementation and keep the `Template DAG 100% compliance`; owners/tasks may be reduced only when not applicable, but mandatory gates cannot be removed.
- For non-trivial tasks, instantiate the `Template DAG 100% compliance` from `orchestrate-multi-agents`; owners/tasks may be reduced only when not applicable, but mandatory gates cannot be removed.

## Mandatory final code review, cross-validation, and factual integrity

- Every implementation, refactor, or fix ends with final code review plus evidence-based cross-validation.

## Governance automation (mandatory)

- Secret scan: `./tools/governance/scan-secrets.sh`
- Instruction sync: `python3 ./tools/governance/sync-instructions.py`
- Compliance audit: `python3 ./tools/governance/audit-compliance.py`
- Precedence audit: `python3 ./tools/governance/verify-precedence.py`

## Skill routing

- Implementation/refactor: `development-standards`.
- Review/PR: `development-standards` + `code-review`.
- Specification-driven workflow (`/speckit.*`, specification authoring, clarification, constitution, planning, tasks, analysis, or implementation from `specs/` artifacts): also load `.github/skills/speckit-workflow/SKILL.md` or `.opencode/skills/speckit-workflow/SKILL.md`.
- Frontend design-centric work: also load `.github/skills/frontend-design/SKILL.md` or `.opencode/skills/frontend-design/SKILL.md`.
- GitHub repository, workflow run, pull request, issue, release, or project-status work via `gh`: also load `.github/skills/gh-operations/SKILL.md` or `.opencode/skills/gh-operations/SKILL.md`.
- GitLab repository, pipeline, merge request, issue, release, or project-status work via `glab`: also load `.github/skills/glab-operations/SKILL.md` or `.opencode/skills/glab-operations/SKILL.md`.
- Build validation, smoke testing, regression, or automated test work: also load `.github/skills/testing-standards/SKILL.md` or `.opencode/skills/testing-standards/SKILL.md`.
- Governance architecture, instructions, skills, preflight gates, routing, CLI-native parity, mirror scope, or governance-toolkit audit/fix loops: also load `.github/skills/governance-audit-loop/SKILL.md` or `.opencode/skills/governance-audit-loop/SKILL.md`.
- Local SonarQube work (scans, quality gates, hotspots, issue review, coverage, or `sonar-project.properties`) against `http://localhost:9001`: also load `sonarqube-local`.

## Orchestration Reference

- Operational matrix, modes, and parallelization rules:
  see ../preflight-prompt/docs/orchestration-matrix.md
- Orchestration templates (S0-S4):
  see ../preflight-prompt/docs/orchestration-templates.md
- validate-fast/full commands for this ecosystem:
  see ../preflight-prompt/docs/validate-catalog.md
- Ownership registry for this ecosystem:
  see ../helen-santos-portfolio-governance/docs/ownership-registry.md
