# AGENTS.md (Go)

<!-- Ready Repo stack template. Replace TODOs and adjust commands to what this repo really uses. -->

## Overview
Go service/module. TODO: what it does and who uses it.

## Commands
| Task | Command |
|---|---|
| Build | `go build ./...` |
| Test (all) | `go test ./...` |
| Test (one) | `go test ./internal/foo -run TestBar -v` |
| Race | `go test -race ./...` |
| Lint | `golangci-lint run` |
| Format | `gofmt -w . && goimports -w .` |
| Check everything | `gofmt -l . && go vet ./... && golangci-lint run && go test -race ./...` |

## Layout
- `cmd/<binary>/` - main packages
- `internal/` - private packages
- `pkg/` - public packages (if any)
- `*_gen.go`, `*.pb.go` - **generated, do not edit**

## Conventions
- Return errors, don't panic. Wrap with context: `fmt.Errorf("loading config: %w", err)`.
- Accept interfaces, return structs. Define interfaces where they're used.
- Pass `context.Context` as the first argument to anything that does I/O.
- Table-driven tests with `t.Run`.
- Keep the standard library first; ask before adding modules.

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
- Run `go mod tidy` after changing imports and include `go.sum` changes.
- TODO: add this repo's own traps.
