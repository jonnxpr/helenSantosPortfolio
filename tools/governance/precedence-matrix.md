# Precedence Matrix (OpenCode, Copilot VS Code, Copilot CLI, Antigravity)

## Cases

1. User-level global instructions vs workspace-level instructions
2. Workspace-level instructions vs repository-level root files (`PRE-FLIGHT.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`)
3. Ordered root contract: `.copilot/base-instructions.md` -> `CLAUDE.md` -> `.github/copilot-instructions.md`
4. Repository root instructions vs path-specific instructions (`.github/instructions/*.instructions.md`)
5. Native CLI/IDE instruction surfaces vs synchronized local skill layers (`.github/skills`, `.opencode/skills`, `.agent/skills`)
6. Nearest `AGENTS.md` / `GEMINI.md` in nested subprojects or child repositories

## Procedure

1. Place a deterministic marker token in each instruction layer under test.
2. Execute a read-only diagnostic prompt in each target runtime (OpenCode, GitHub Copilot VS Code, GitHub Copilot CLI, Claude Code, and Antigravity / Gemini).
3. Record the effective resolution order observed in agent behavior.
4. Confirm alignment with the canonical precedence line declared in root files.

## Automated verification

- Generate precedence report: `python tools/governance/verify-precedence.py`
- Enforce strict mode in CI: `python tools/governance/verify-precedence.py --strict`
