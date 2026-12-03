# AGENTS.md (Python (uv / pip))

<!-- Ready Repo stack template. Replace TODOs and adjust commands to what this repo really uses. -->

## Overview
Python 3.11+ package/service. TODO: what it does and who uses it.

## Commands
| Task | Command |
|---|---|
| Install | `uv sync   # or: python -m venv .venv && pip install -e '.[dev]'` |
| Test (all) | `uv run pytest` |
| Test (one) | `uv run pytest tests/test_foo.py::test_bar -x` |
| Lint | `uv run ruff check .` |
| Format | `uv run ruff format .` |
| Type-check | `uv run mypy src` |
| Check everything | `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest` |

## Layout
- `src/<package>/` - library code
- `tests/` - pytest tests, mirroring `src/` layout
- `pyproject.toml` - deps and tool config (single source of truth)

## Conventions
- Type hints on all public functions.
- Use `pathlib` over `os.path`, f-strings over `%`/`format`.
- Raise specific exceptions; never bare `except:`.
- Add dependencies to `pyproject.toml` (ask first), never just `pip install` them.
- Tests use plain pytest functions and fixtures, not unittest classes.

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
- Always run tools through the project env (`uv run ...` or activated `.venv`), not system Python.
- TODO: add this repo's own traps.
