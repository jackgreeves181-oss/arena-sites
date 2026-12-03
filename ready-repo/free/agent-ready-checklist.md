# Agent-ready repo checklist

Tick each item. Twelve or more ticks = an agent can work here well.

## Instructions
- [ ] `AGENTS.md` at the root, under ~150 lines
- [ ] Exact install, test, single-test, lint and type-check commands in it
- [ ] Generated / vendored directories marked "do not edit"
- [ ] An "Ask before you" list (deps, schema, CI, public APIs)
- [ ] Pointer files for every tool the team uses (CLAUDE.md, Cursor, Copilot)
- [ ] Nested files for directories with their own rules

## Repo
- [ ] One command runs all checks (lint + types + tests)
- [ ] The test suite runs in under ~5 minutes locally, or a fast subset exists
- [ ] Tests are deterministic (no known flaky tests left unmarked)
- [ ] `.env.example` lists every variable with safe dev defaults
- [ ] App can run locally without production access (fixtures/seed data)
- [ ] Lockfile committed; runtime version pinned (`.nvmrc`, `.python-version`, `rust-toolchain.toml`, `go.mod`)
- [ ] Linter and formatter configured and enforced in CI

## Safety
- [ ] Agent permission settings committed (e.g. `.claude/settings.json`)
- [ ] Secrets files denied to the agent; no production credentials in dev
- [ ] Branch protection on `main`; agents work on branches and open PRs

## Upkeep
- [ ] Instruction file reviewed in PRs like code
- [ ] Every command in it re-run at least once a quarter
