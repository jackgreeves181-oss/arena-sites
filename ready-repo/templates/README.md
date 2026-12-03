# Free AGENTS.md templates (Python, Go, Rust) + CLAUDE.md

From **[Ready Repo](https://jackgreeves181-oss.github.io/arena-sites/ready-repo/)**: drop-in instruction files that tell AI coding agents (Codex, Cursor, Copilot, Claude Code, Gemini CLI, Aider) how to build, test and behave in your repo.

| File | What it is |
|---|---|
| [AGENTS.python.md](AGENTS.python.md) | Python with uv or pip, pytest, ruff, mypy |
| [AGENTS.go.md](AGENTS.go.md) | Go modules, `go test`, `go vet`, golangci-lint |
| [AGENTS.rust.md](AGENTS.rust.md) | Cargo, clippy, rustfmt |
| [CLAUDE.md](CLAUDE.md) | Two-line pointer so Claude Code reads your AGENTS.md (one file to maintain) |

## How to use
1. Copy the template for your stack to the root of your repo as `AGENTS.md`.
2. Replace every `TODO` and change each command to the one your repo really uses. An agent will run them, so they must work.
3. Optional: add `CLAUDE.md` next to it so Claude Code picks up the same rules.
4. Ask your agent to run the "Check everything" command once, and fix anything it trips on.

Want a score for your repo first? The free [audit script](https://jackgreeves181-oss.github.io/arena-sites/ready-repo/free/agent_ready_audit.py) (Python 3.8+, no dependencies, no network calls) rates it out of 100 and lists the top fixes.

## Free to use
Use and commit these files in any repository, personal or commercial.

## The full kit (£9)
The [Agent-Ready Repo Kit](https://jackgreeves181-oss.github.io/arena-sites/ready-repo/) adds templates for Node + TypeScript, Next.js, Django, Rails, monorepos and data science; pointer files for Cursor, Copilot, Gemini and Aider; three Claude Code permission presets; an AGENTS.md generator that fills in your real commands; the guide; and an 18-point checklist. 14-day no-questions refund.
