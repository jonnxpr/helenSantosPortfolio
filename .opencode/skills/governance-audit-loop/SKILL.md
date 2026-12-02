---
name: governance-audit-loop
description: Reusable skill for auditing and hardening AI instructions, skills, preflight gates, routing, CLI-native parity, and hub mirrors until zero actionable findings remain.
---

# Skill: governance-audit-loop

## When to use

- Repository or multi-repo workspace AI governance audits
- Instruction, skill-mirror, preflight-gate, or routing drift remediation
- CLI-native parity checks across OpenCode, GitHub Copilot VS Code, GitHub Copilot CLI, Claude Code, and Antigravity / Gemini
- Portability checks (removing machine-specific paths, fixing EOL/CRLF issues, validating references)
- Sibling `*-governance` registry and non-git hub mirror consistency checks

## Target discovery (dynamic — never hardcode paths)

1. Resolve target repositories dynamically from user arguments, current working repository, or `python tools/governance/validate-mandatory-rules.py --workspace-root <dir>`.
2. Distinguish standard `.git` directories from Git worktrees (`.git` file) so automated fixes never leak into parallel worktrees unless explicitly targeted.
3. Classify each discovered target by its governance contract:
   - **Product / template repository**: runs `audit-compliance.py --strict`, `verify-precedence.py --strict`, `sync-instructions.py --check`, `sync-skills.py --check`, and `scan-secrets.py`.
   - **Sibling governance repository (`*-governance`)**: runs `audit-self.py --strict` (and mirror `--check` when its operational hub is present on disk).

## Autonomous verify/fix loop

1. **Phase 0 — Deep qualitative inspection**: review instruction clarity, contradictions, broken path references, leaked machine paths, CRLF/EOL risks, and missing skill routing.
2. **Phase 1 — Automated governance gates**: run all applicable governance validators on every discovered target; treat `0 active repositories` as an incomplete/blocked audit, never as `PASS`.
3. **Phase 2 — Minimal safe remediation**: fix findings by owning repository in minimal, idempotent batches preserving existing domain knowledge.
4. **Phase 3 — Re-verification**: re-run qualitative + automated checks autonomously until **zero actionable findings** remain.

Only pause for user input on destructive/irreversible actions, genuine source-of-truth conflicts, material ambiguity, external credential/permission blocks, or `--dry-run`.

## Mandatory final code review, cross-validation, and factual integrity

- Finish only after final code review plus evidence-based cross-validation against at least two independent sources of evidence.
- Validate correctness, portability, security, and governance-surface consistency before marking work complete.
