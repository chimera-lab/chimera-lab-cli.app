# Contributing to chimera-lab-cli

Thanks for your interest in contributing! This guide explains how to propose changes, follow project conventions, and ship high‑quality updates to the CLI.

The project goal: a Python CLI to manage chimera-lab organizations, repositories, docs, templates, and automation.


## Quick Start

```bash
# 1) Fork and clone
git clone https://github.com/<you>/chimera-lab-cli.app.git
cd chimera-lab-cli.app

# 2) Create a virtual environment (Python 3.8+)
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows

# 3) Install in editable mode
pip install -e .

# 4) Sanity check
cmr --help
cmr org list
```


## Branching & Commits

- Create small, focused branches: `feat/<short-name>`, `fix/<short-name>`, `docs/<short-name>`
- Use Conventional Commits:
  - `feat: add org projects command`
  - `fix: handle missing meta.json safely`
  - `docs: update DEVELOPMENT.md with test tips`
  - `refactor: simplify Walker repo traversal`
  - `chore: bump version to v0.2.0`

Include a concise description body when helpful. Reference issues like `Closes #59`.


## Pull Requests

- Keep PRs scoped and reviewable (avoid unrelated changes)
- Include a clear summary, screenshots/CLI output where relevant
- Ensure commands have helpful `--help` text and error handling
- Link related issues and describe the user impact
- Confirm manual checks (see below) before requesting review


## Project Standards (must‑read)

This CLI follows consistent patterns. Please align with these standards:

- Python: 3.8+ with required type hints on all public functions
- CLI: Typer for commands/subcommands and options
- Output: Rich for tables, colors, syntax highlighting (avoid `print()`)
- Data: Pydantic v2 models (e.g., `RepoModel`) for validation
- Discovery: Use `Walker` for org/repo paths (no hardcoded paths)
- Errors: Show clear Rich messages and exit via `typer.Exit(1)`
- Docstrings: Google‑style docstrings for commands and public functions
- Environment: read config from env vars (e.g., `CHIMERA_LAB_CLI_ORG_PATH`)

Refer to the detailed guides:
- .github/docs/CLI_GUIDELINES.md
- .github/docs/DEVELOPMENT.md
- .github/docs/ARCHITECTURE.md


## Adding Commands

Follow the Typer pattern used across the codebase:

- Group new commands in `src/cmrlab/` under an appropriate module
- Register Typer groups in `app.py` (or respective aggregator)
- Prefer small helpers over large monolithic functions
- Ensure all parameters have type hints, `help` text, and sensible defaults
- Format output with Rich tables and styles; keep output stable and readable

Example option pattern:

```python
output: OutputFormat = typer.Option(
    OutputFormat.table,
    "--output", "-o",
    help="Output format (table or json)",
)
```


## Manual Checks (before PR)

- Install/editable and baseline CLI works: `cmr --help`
- Command help is descriptive: `cmr <group> <cmd> --help`
- Typical flows run cleanly:
  - `cmr org list`
  - `cmr org topic`
  - `cmr org projects`
- Documentation validation:
  ```bash
  cmr docs check
  ```
- No stray `print()`; use Rich `Console`
- No hardcoded paths; use `Walker`
- Errors have friendly messages; raise `typer.Exit(1)` for failures


## Testing

- Pytest scaffolding is being added incrementally. Prefer targeted unit tests where feasible (for helpers and pure logic)
- When tests are present:
  ```bash
  pytest -q
  ```
- For CLI features, include manual verification steps in the PR description


## Style & Linting

- Type hints required; keep signatures explicit
- Keep functions small and focused
- Avoid one‑letter variables
- Keep public APIs stable; avoid breaking changes without discussion
- Match the existing code structure and naming


## Documentation

- Update docs alongside code changes
  - Add or update command docstrings
  - Update human docs in `.github/docs/` when behavior changes
  - Keep knowledge base files concise (<200 lines each)
- Include examples (commands and outputs) in PRs when adding features


## Security & Secrets

- Never commit secrets; use environment variables
- Handle API tokens via env (e.g., `CHIMERA_LAB_CLI_GITHUB_API`)
- Treat GitHub rate limits and errors gracefully


## Getting Help

Open a Discussion or Issue with a clear description, repro steps, and proposed approach when possible.

Thanks again for contributing to chimera-lab-cli!
