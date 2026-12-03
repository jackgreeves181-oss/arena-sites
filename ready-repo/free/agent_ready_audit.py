#!/usr/bin/env python3
"""Agent-ready audit (Ready Repo kit).

Scores a repository on how well AI coding agents can work in it.
Read-only: it never changes your files and makes no network calls.

Usage: python3 agent_ready_audit.py [path-to-repo]
"""
import json, pathlib, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
if not root.is_dir():
    sys.exit(f"Not a directory: {root}")

def exists(*names):
    return any((root / n).exists() for n in names)

def read(name):
    p = root / name
    try:
        return p.read_text(errors="ignore") if p.is_file() else ""
    except OSError:
        return ""

instr_files = [n for n in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".github/copilot-instructions.md") if exists(n)]
main_instr = read("AGENTS.md") or read("CLAUDE.md")
lines = main_instr.count("\n")
low = main_instr.lower()

pkg = {}
if exists("package.json"):
    try:
        pkg = json.loads(read("package.json")).get("scripts", {}) or {}
    except ValueError:
        pkg = {}
make = read("Makefile") + read("justfile") + read("Justfile")

checks = []
def check(ok, points, label, fix):
    checks.append((bool(ok), points, label, fix))

check(instr_files, 15, "Agent instruction file present", "Add AGENTS.md (start from templates/AGENTS.base.md).")
check(main_instr and lines <= 200, 5, "Instruction file is concise (<= 200 lines)",
      "Trim it; move directory-specific rules into nested AGENTS.md files.")
check("test" in low and ("`" in main_instr), 10, "Instruction file gives exact test commands",
      "Add a Commands table with install/test/single-test/lint commands.")
check(any(w in low for w in ("do not edit", "don't edit", "generated")), 5, "Generated/vendored dirs called out",
      "Mark build output and generated code as 'do not edit'.")
check(any(w in low for w in ("ask before", "never", "do not")), 5, "Boundaries listed",
      "Add 'Ask before you' and 'Never' sections.")
check("test" in pkg or "test" in make or exists("pytest.ini", "tox.ini", "noxfile.py") or "[tool.pytest" in read("pyproject.toml")
      or exists("go.mod", "Cargo.toml"), 10, "One standard test command",
      "Expose tests as `npm test` / `make test` / pytest config.")
check("lint" in pkg or "lint" in make or exists(".eslintrc", ".eslintrc.json", "eslint.config.js", "eslint.config.mjs", "ruff.toml", ".golangci.yml", "clippy.toml", ".rubocop.yml")
      or "[tool.ruff" in read("pyproject.toml"), 8, "Linter configured", "Configure a linter so the agent can self-check style.")
check(exists("tsconfig.json", "mypy.ini", "pyrightconfig.json", "go.mod", "Cargo.toml") or "[tool.mypy" in read("pyproject.toml"),
      7, "Type checking available", "Add type checking (tsc, mypy/pyright).")
check(exists("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb", "uv.lock", "poetry.lock", "Pipfile.lock", "go.sum", "Cargo.lock", "Gemfile.lock"),
      7, "Lockfile committed", "Commit your lockfile for reproducible installs.")
check(exists(".nvmrc", ".node-version", ".python-version", ".tool-versions", "rust-toolchain.toml", "go.mod", ".ruby-version"),
      5, "Runtime version pinned", "Pin the runtime (.nvmrc, .python-version, .tool-versions...).")
env_used = exists(".env") or "process.env" in read("src/index.ts") or "os.environ" in read("settings.py")
check(exists(".env.example", ".env.sample", ".env.template") or not env_used, 6, ".env.example present (if env vars used)",
      "Add .env.example listing every variable with safe defaults.")
check(exists(".github/workflows", ".gitlab-ci.yml", ".circleci", "azure-pipelines.yml"), 5, "CI configured",
      "Run lint and tests in CI so agent PRs are checked.")
check(exists(".claude/settings.json"), 5, "Agent permission settings committed",
      "Copy a preset from templates/claude-settings/ to .claude/settings.json.")
gi = read(".gitignore")
check(".env" in gi, 4, ".env is git-ignored", "Add .env to .gitignore.")
check(exists("README.md", "README.rst", "README"), 3, "README present", "Add a short README.")

score = sum(p for ok, p, *_ in checks if ok)
total = sum(p for _, p, *_ in checks)
pct = round(100 * score / total)
grade = "A" if pct >= 85 else "B" if pct >= 70 else "C" if pct >= 50 else "D"

print(f"\nAgent-ready audit: {root}\n")
for ok, p, label, fix in checks:
    print(f"  [{'x' if ok else ' '}] {label} ({p})")
print(f"\nScore: {score}/{total} ({pct}%), grade {grade}")
print(f"Instruction files found: {', '.join(instr_files) or 'none'}")
todo = [(p, label, fix) for ok, p, label, fix in checks if not ok
        and (main_instr or label == "Agent instruction file present" or "Instruction file" not in label)]
if todo:
    print("\nTop fixes:")
    for p, label, fix in sorted(todo, reverse=True)[:6]:
        print(f"  - {fix}")
print()
