# Coding Behavior & Workflow

> Source: [andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) — behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.
>
> **Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.
> Related common rules: code quality and self-review → [coding-style.md](coding-style.md) · TDD detail → [testing.md](testing.md) · secrets → [security.md](security.md).

## Part A — Coding Behavior

### 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

### 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

### 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

### 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

Never mark a task complete without proving it works: run tests, check logs, show the diff, demonstrate the behavior. When relevant, diff behavior between the old and the new version. Bar: "Would a staff engineer approve this?"

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

## Part B — Workflow Orchestration

> How to execute non-trivial work. EXTENDS Part A — does not repeat it.
> (Simplicity → A2. Minimal blast radius → A3. Success criteria → A4.)

### 1. Plan Mode by Default
- Enter plan mode for any non-trivial task (3+ steps, or an architectural decision).
- Write the spec upfront to remove ambiguity before touching code.
- Use plan mode for verification steps too, not only for building.
- If work goes sideways, stop and re-plan immediately.
- Skip plan mode for trivial, single-step edits.

### 2. Subagent Strategy
- Offload research, exploration, and parallel analysis to subagents to keep main context clean.
- One task per subagent — keep each focused. Brief it fully: goal, what is ruled out, files to read, what done looks like.
- Independent operations run in parallel, in one message; dependent ones run in sequence.
- Return conclusions to the main thread, not raw file dumps.
- Don't spin up a subagent for a task you can finish in one or two direct calls.
- Which agent for which job: the agent table in `~/.claude/CLAUDE.md`. Each agent's model is set in its own frontmatter (`model:`), not here.

### 3. Self-Improvement Loop
- After any user correction, record it in `tasks/lessons.md` (repo root of the current project). First check whether the error already belongs to an open error group (in the AI Brain vault: `python3 "QN OS/.claude/skills/revise-from-feedback/scripts/lessons_ledger.py" groups`). If it does, write a short entry only: title, one sentence of what happened, the session id, the group id. Write a full lesson only when no open group fits.
- Turn each lesson into a rule that prevents the same mistake.
- Review `tasks/lessons.md` at the start of each session.
- Iterate until the mistake stops recurring.

### 4. Demand Elegance (Balanced)
- For non-trivial changes, pause: "Is there a simpler, more elegant way?"
- If a fix feels hacky, redo it cleanly knowing what you now know.
- Challenge your own work before presenting it.
- Skip this for simple, obvious fixes — don't over-engineer.

### 5. Autonomous Bug Fixing
- Given a bug report, logs, or failing tests: fix it without hand-holding.
- Point yourself at the error, resolve it, then verify the fix.
- Fix failing CI without being told how.

## Part C — Task Management

Track every non-trivial task where the current project says to. A project with its own convention keeps it (for example the AI Brain vault writes one folder per effort under `QN OS/tasks/<effort>/`, rule `QN OS/.claude/rules/agents-issue-tracker.md`). A project without one uses `tasks/todo.md` at its repo root.

1. **Plan first** — write the plan as checkable items.
2. **Confirm the plan** — check in with the user before implementing.
3. **Track progress** — tick items off as you complete them.
4. **Document results** — add a review section when done.
5. **Capture lessons** — record each correction in `tasks/lessons.md` of the project: a short entry under an open error group when one fits, a full lesson otherwise (Part B3).

## Part D — Additional Principles

- **No laziness** — find root causes; no temporary patches; senior-engineer standard.
- **Stop and ask** — when an action is destructive, irreversible, or externally visible
  (push/send/delete/secrets), confirm before acting. (Ambiguity → A1 Think Before Coding.)

## Part E — Git

- **Commit only when the user asks, each time.** A standing approval does not carry over to later commits. Commit only the files of the current task; files another session is still changing stay out (use a temporary index).
- **Message format:** `<type>: <description>`, optional body. Types: feat, fix, refactor, docs, test, chore, perf, ci.
- **Repos without a remote** (the AI Brain vault): commit locally is the last step; do not mention push, pull or pull requests.
- **Co-author line:** keep the `Co-Authored-By` line that Claude Code adds at the end of each commit message, so git history shows which commits Claude wrote.
- Never bypass git hooks (`--no-verify`); fix what the hook reports instead.
