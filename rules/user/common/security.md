# Security

## Secrets

- Never put a secret (API key, password, token, refresh token) in code, in a committed file, in a URL or in a chat reply. Read it from an environment variable or a file outside the repo (for example `~/.config/qnos/`, a `.env` that git ignores).
- Before every commit, check the staged diff for secrets. A public repo (qnos-harness) must also carry no real names, figures or sentences from the vault.
- A secret that may have leaked is rotated, not just deleted from the file.

## Inputs and queries

- Validate data at system boundaries: user input, API responses, file content, cells read from a sheet. Fail fast with a clear message.
- Database queries (Postgres, Neo4j Cypher) use parameters, never string concatenation.

## Safety switches

- Never bypass a safety check: no `--no-verify`, no skipping permissions, no turning off a hook to get past it. Fix what it reports.

## When a security issue is found

Stop, use the `security-reviewer` agent, fix CRITICAL issues before continuing, rotate any exposed secret, then look for the same issue elsewhere.
