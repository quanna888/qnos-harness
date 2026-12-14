# Coding Style

Applies whenever Claude writes or edits code: scripts, hooks, pipelines, slide builders, tests. Language rules in `python/`, `typescript/`, `java/`, `web/` extend this file.

## Before writing new code

- Look for what already exists first: a script or skill in the same repo, the standard library, then a well-known package. Prefer adopting a proven approach over writing net-new code when it meets the requirement.
- Confirm library behaviour from its own documentation (Context7 or the vendor docs) before relying on it.

## Writing

- **Immutability:** create new objects, never mutate existing ones in place. Hidden side effects are the commonest source of bugs in data scripts.
- **Small units:** functions under 50 lines, files 200 to 400 lines typical and 800 at most, nesting at most four levels (use early returns). Organise by feature, not by type.
- **Errors:** handle them explicitly at every level, give a message the user can act on, never swallow an error silently.
- **No hardcoded values:** constants or config. Secrets follow `security.md`.
- **No debug leftovers:** no stray print or console.log in finished code.

## Self-review before reporting done

1. Read the diff once against the checklist above.
2. Run the tests (`testing.md`) and show the result.
3. For a non-trivial change, ask the `code-reviewer` agent for a read that is not anchored on yours; use `security-reviewer` when the code touches credentials, user input, files outside the repo or external calls.
4. Fix every finding rated CRITICAL or HIGH before reporting; note MEDIUM and LOW in the report.

| Level | Meaning | Action |
|---|---|---|
| CRITICAL | Security hole or data-loss risk | Block: fix first |
| HIGH | Bug or significant quality issue | Fix before reporting done |
| MEDIUM | Maintainability concern | Fix when cheap, else report |
| LOW | Style or minor suggestion | Optional |
