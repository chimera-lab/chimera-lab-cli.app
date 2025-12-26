````markdown

# :building_construction: Architecture

## :book: Table of Contents

  - [:book: Table of Contents](#book-table-of-contents)


## :book: Table of content

- [Table of content](#table-of-content)


## :book: Table of content



## :clipboard: Overview

chimera-lab-cli is a Typer-based CLI for managing multi-repository organizations (chimera-lab.*). It centralizes repository discovery, documentation validation, and organization utilities with consistent output via Rich and strict data modeling via Pydantic v2.

## Test Repository

**Important**: The `test.repository/` submodule is a **chimera-lab structured repository** used for testing CLI commands, NOT a directory containing test scripts.

- **Purpose**: Provides a real chimera-lab repository structure to test commands like `cmr docs check`, `cmr repo sync`, etc.
- **Location**: Git submodule at `test.repository/`
- **Structure**: Contains `.chimera-lab/` metadata, docs, and files following chimera-lab conventions
- **Not for**: Unit tests or test scripts (those are in the submodule itself)

## Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| CLI | Typer (0.12+) | Command groups, arguments/options |
| Output | Rich (13.9+) | Tables, colors, progress, errors |
| Models | Pydantic v2 | Validation and serialization |
| Git | GitPython | Repository traversal, submodules |
| HTTP | requests | GitHub API (future integration) |
| XML | lxml | GraphML generation (graph module) |
| Markdown | markdown-it-py | README/links parsing for checks |

## :building_construction: Architecture Layers

```
┌───────────────────────────────────────┐
│       CLI Entry Point (main.py)       │
└──────────────┬────────────────────────┘
               │
┌──────────────▼────────────────────────┐
│        Application Core (app.py)      │
│     Registers active command groups   │
└──────────────┬────────────────────────┘
               │
┌──────────────▼────────────────────────┐
│     Command Groups (Typer modules)    │
│  ┌────────┬────────┬───────────────┐  │
│  │  cwd   │  repo  │     docs      │  │
│  └────────┴────────┴───────────────┘  │
│  Available modules (not all wired):   │
│  graph, rules, template, tree         │
└──────────────┬────────────────────────┘
               │
┌──────────────▼────────────────────────┐
│     Utilities and Data Models         │
│  Walker (path discovery)              │
│  Pydantic models (issues, labels, …)  │
└──────────────┬────────────────────────┘
               │
┌──────────────▼────────────────────────┐
│          External Systems             │
│  Filesystem, Git, GitHub API          │
└───────────────────────────────────────┘
```

## Core Components

### Entry Point

- File: [src/cmrlab/main.py](../../src/cmrlab/main.py)
- Maps to console script `cmr` via pyproject.

```python
from cmrlab.app import ChimeraLab

def main():
    app = ChimeraLab(
        name="cmr",
        no_args_is_help=True,
        invoke_without_command=True,
        help="Manages chimera-lab based orgs",
    )
    app()
```

### Application Core

- File: [src/cmrlab/app.py](../../src/cmrlab/app.py)
- Registers active command groups.

```python
class ChimeraLab(Typer):
    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.add_typer(cwd)
        self.add_typer(repo)
        self.add_typer(docs)
```

### Command Groups

- cwd: [src/cmrlab/cwd.py](../../src/cmrlab/cwd.py)
  - Resolves and prints organization/repository paths using `Walker`.
- repo: [src/cmrlab/repo.py](../../src/cmrlab/repo.py)
  - Reads `.chimera-lab/issues.json` and validates with `IssueCollection`.
  - Milestones/labels stubs prepared.
- docs: [src/cmrlab/docs.py](../../src/cmrlab/docs.py)
  - Implements documentation validation pipeline with structured issues/warnings.
- graph: [src/cmrlab/graph.py](../../src/cmrlab/graph.py) (module present; not registered in `app.py`)
  - Graph/summary utilities for repositories (text/table/json/graphml).
- template/rules/tree: stubs ([src/cmrlab/template.py](../../src/cmrlab/template.py), [src/cmrlab/rules.py](../../src/cmrlab/rules.py), [src/cmrlab/tree.py](../../src/cmrlab/tree.py)).

## Walker Utility

- File: [src/cmrlab/walker.py](../../src/cmrlab/walker.py)
- Purpose: Robust path discovery for organization and repositories.
- Key methods:
  - `Walker.get_org_path(level: int = 1) -> str`: Walks upward until `.chimera-lab/` root with `.org` suffix; falls back to `CHIMERA_LAB_CLI_ORG_PATH`.
  - `Walker.get_repo_path(level: int = 1) -> str`: Walks upward until a path containing `.chimera-lab/`.
  - `Walker.get_repos(level: int = 1) -> List[RepoModel]`: Traverses git submodules recursively and assembles repository metadata.

## Type System

- Location: [src/cmrlab/types/](../../src/cmrlab/types)

Representative models:

- Repository: [repository.py](../../src/cmrlab/types/repository.py)

```python
class RepoModel(BaseModel):
    name: str = ""
    parent: str = ""
    template: str = ""
    path: str = ""
    level: int = 0
    is_planned: bool = False
    is_template: bool = False
```

- Issues: [issues.py](../../src/cmrlab/types/issues.py)

```python
class IssueModel(BaseModel):
    title: str = ""
    id: Optional[int] = None
    milestone: Optional[str] = None
    estimate_hours: Optional[int] = None
    is_created: bool = False

class IssueCollection(BaseModel):
    items: List[IssueModel] = []
```

- Labels: [labels.py](../../src/cmrlab/types/labels.py)
- Milestones: [milestones.py](../../src/cmrlab/types/milestones.py)
- Validation (docs): [validation.py](../../src/cmrlab/types/validation.py)

```python
class ValidationIssue(BaseModel):
    severity: str
    check_type: str
    file_path: str
    line_number: Optional[int] = None
    message: str
    fixable: bool = False

class ValidationResult(BaseModel):
    issues: List[ValidationIssue] = []
    total_errors: int = 0
    total_warnings: int = 0
```

## :books: Documentation Validation Pipeline

- Command: `cmr docs check [path] [--strict] [--check-external]`
- Flow in [src/cmrlab/docs.py](../../src/cmrlab/docs.py):
  - Load metadata: `.chimera-lab/meta.json` (warning if missing; parse errors as errors).
  - Resolve template name (inferred from metadata or repo name).
  - README checks: presence, minimum length, required template version comment.
  - Template file parity: compare sections with `.github/.template/**/*.md`.
  - Header emojis: enforce approved prefixes in README headings.
  - Link rules: anchor validity, label-prefix conventions, optional external reachability.
  - Topic submodules: require a Submodules section and per-submodule intro presence.
  - Summarize and print Rich table with relative paths; nonzero errors cause nonzero exit; `--strict` also fails on warnings.

## Data Flows

- Repo issues

```
cmr repo issues
  ├─ Walker.get_repo_path()
  ├─ Read .chimera-lab/issues.json
  └─ Pydantic-validate into IssueCollection
```

- Docs check

```
cmr docs check
  ├─ Load meta.json → resolve template
  ├─ README + template + emoji + links
  ├─ Submodules (topic repos)
  └─ Summarize → Rich table + exit code
```

## :wrench: Configuration

- Environment variables
  - `CHIMERA_LAB_CLI_ORG_PATH`: Organization root fallback
  - `CHIMERA_LAB_CLI_GITHUB_API`: GitHub token (future repo ops)
- Repository files
  - `.chimera-lab/meta.json`, `issues.json`, `milestones.json`, `labels.json`
  - `.github/.template/`: README and documentation templates (often submodule)

## :inbox_tray: Build & Install

- PyProject: [pyproject.toml](../../pyproject.toml)
  - Console script: `cmr = "cmrlab.main:main"`
- Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
cmr --help
```

## Error Handling

- Rich-formatted messages and explicit exits via `typer.Exit(1)` for failure states.
- Pydantic `ValidationError` is surfaced as readable Rich output where applicable.

## Extensibility

- Add a command: create a `Typer` module under `src/cmrlab/`, then `self.add_typer(new_group)` in [src/cmrlab/app.py](../../src/cmrlab/app.py).
- Add a model: create under `src/cmrlab/types/` with strict fields; prefer v2 patterns and explicit types.

## Notes & Future Work

- `graph.py` exists and can output JSON/GraphML summaries but is not registered in the root app.
- `rules.py`, `template.py`, and `tree.py` are placeholders for future features.
- Planned GitHub API integrations will use requests with token from `CHIMERA_LAB_CLI_GITHUB_API`.

````
