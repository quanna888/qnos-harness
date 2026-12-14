# Testing

## What must have tests

- **Logic:** code that computes numbers, parses or maps data, decides a verdict, or rewrites files. Write the test first (RED), run it and see it fail, write the minimum code (GREEN), then clean up.
- **Bug fixes:** first a test that reproduces the bug, then the fix.
- **Code that reads or writes a real source** (Google Sheets, Grist, Neo4j, the vault): run it once on a copy or a sample before running it on the real source, and report what changed.

No fixed coverage percentage and no end-to-end suite are required: most scripts here are one-person tools without a user interface. Add an end-to-end check only for a flow a person clicks through.

## When a test fails

1. Fix the implementation, not the test, unless the test itself is wrong; say which.
2. Check test isolation and mocks.
3. Use the `tdd-guide` agent for a stubborn case.
