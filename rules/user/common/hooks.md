---
paths:
  - "**/hooks/**"
  - "**/settings.json"
  - "**/.claude/settings*.json"
---
# Hooks

Loads only when a session touches a hook script or a settings file.

- Hook types: PreToolUse (before a tool runs: validate, block), PostToolUse (after: format, check), Stop (end of turn: final check), SessionStart (inject context).
- In the AI Brain vault, hooks live in the qnos-harness repo (`hooks/`) and reach the vault through `make release`; never edit the released copy in `QN OS/.claude/`.
- Never edit `settings.local.json`, never use the skip-permissions flag, never disable a hook to get past it.
- A new hook needs a test in the harness test suite before release, and a switch to turn it off (`QNOS_DISABLED_HOOKS`).
