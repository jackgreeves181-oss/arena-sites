# AGENTS.md (Rust)

<!-- Ready Repo stack template. Replace TODOs and adjust commands to what this repo really uses. -->

## Overview
Rust crate/workspace. TODO: what it does and who uses it.

## Commands
| Task | Command |
|---|---|
| Build | `cargo build` |
| Test (all) | `cargo test --all-features` |
| Test (one) | `cargo test -p crate_name test_name` |
| Lint | `cargo clippy --all-targets --all-features -- -D warnings` |
| Format | `cargo fmt` |
| Check everything | `cargo fmt --check && cargo clippy --all-targets -- -D warnings && cargo test` |

## Layout
- `src/lib.rs` / `src/main.rs` - crate roots
- `crates/` - workspace members (if a workspace)
- `tests/` - integration tests
- `target/` - **build output, do not edit**

## Conventions
- No `unwrap()`/`expect()` in library code; use `?` and typed errors (`thiserror`). `anyhow` only in binaries.
- No new `unsafe` without asking and a `// SAFETY:` comment.
- Prefer borrowing over cloning; clone only when ownership is truly needed.
- Public items get doc comments with an example when non-obvious.

## Workflow
- Make the smallest change that solves the task; don't refactor unrelated code.
- Run the "Check everything" command before saying you're done. Never skip, delete or weaken a test to make it pass.
- Commit messages: TODO.

## Ask before you
- add, remove or upgrade a dependency
- change a public API, schema or migration
- edit CI, deployment or infrastructure files

## Never
- commit or print secrets, `.env` or key files
- push directly to `main`

## Gotchas
- Clippy runs with `-D warnings` in CI; fix warnings, don't `allow` them without a reason.
- TODO: add this repo's own traps.
