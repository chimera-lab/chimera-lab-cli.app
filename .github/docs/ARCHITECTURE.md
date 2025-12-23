# Architecture

> 💡 **Quick Reference**: For AI-optimized CLI architecture reference, see [system.knowledge.md](../knowledge/system.knowledge.md). For command details, see [commands.knowledge.md](../knowledge/commands.knowledge.md).

Technical architecture of chimera-lab-cli application.

## Overview

chimera-lab-cli is a Python-based command-line tool built with Typer for managing multi-repository organizations. It provides commands for repository management, documentation automation, graph generation, and project planning.

## Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **CLI Framework** | Typer 0.14+ | Command-line interface and argument parsing |
| **Output Formatting** | Rich 13.9+ | Terminal formatting, tables, colors, progress |
| **Data Validation** | Pydantic 2.11+ | Type validation and serialization |
| **Git Operations** | GitPython 3.1+ / pygit2 1.16+ | Repository traversal and operations |
| **HTTP Requests** | requests 2.32+ | GitHub API communication |
| **XML Processing** | lxml 5.3+ | GraphML generation |
| **Markdown** | markdown-it-py 3.0+ | Documentation parsing |

## Architecture Layers

```
┌─────────────────────────────────────────┐
│         CLI Entry Point (main.py)       │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│      ChimeraLab App (app.py)            │
│      Aggregates command groups          │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│     Command Groups (Typer instances)    │
│  ┌────────┬────────┬────────┬────────┐ │
│  │  cwd   │  repo  │  docs  │ graph  │ │
│  └────────┴────────┴────────┴────────┘ │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│    Utilities and Helpers                │
│  ┌────────────┬───────────────────────┐ │
│  │   Walker   │   Pydantic Models     │ │
│  │ (path nav) │  (data validation)    │ │
│  └────────────┴───────────────────────┘ │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│    External Systems                     │
│  ┌────────────┬───────────────────────┐ │
│  │ Filesystem │   GitHub API / Git    │ │
│  └────────────┴───────────────────────┘ │
└─────────────────────────────────────────┘
```

## Core Components

### 1. Entry Point (`main.py`)

```python
from cmrlab.app import ChimeraLab

def main():
    app = ChimeraLab(
        name="cmr",
        no_args_is_help=True,
        invoke_without_command=True,
        help="Manages chimera-lab based orgs"
    )
    app()
```

**Responsibilities**:
- Define main entry point
- Initialize ChimeraLab application
- Registered as `cmr` command via `pyproject.toml`

### 2. Application Core (`app.py`)

```python
class ChimeraLab(Typer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_typer(cwd)
        self.add_typer(repo)
        # ... other command groups
```

**Responsibilities**:
- Extend Typer base class
- Register command groups
- Provide root command structure

### 3. Command Groups

Each command group is a separate module implementing `Typer` instance:

#### `cwd.py` - Current Working Directory
- Display organization/repository paths
- Uses Walker for path discovery

#### `repo.py` - Repository Management
- Issue creation/synchronization
- Milestone management
- Label management
- Reads JSON configurations
- Integrates with GitHub API

#### `docs.py` - Documentation (Stub)
- Documentation validation (to be implemented)
- Auto-fix documentation issues

#### `graph.py` - Graph Generation
- GraphML XML generation
- Multiple output formats (JSON, table, text, graphml)
- Enum-based output type selection
- Repository relationship visualization

#### `template.py` - Template Management (Stub)
- Template update operations

#### `rules.py` - Rule Enforcement (Stub)
- Rule checking and validation

### 4. Walker Utility (`walker.py`)

**Core navigation utility for path discovery**:

```python
class Walker:
    dir: str = ".chimera-lab/"  # Marker directory
    env: str = "CHIMERA_LAB_CLI_ORG_PATH"  # Env fallback
    
    @staticmethod
    def get_org_path(level: int = 1) -> str:
        # Walk up directory tree looking for .chimera-lab/
        # Fall back to environment variable
    
    @staticmethod
    def get_repo_path(level: int = 1) -> str:
        # Find repository root
    
    @staticmethod
    def get_repos(level: int = 1) -> List[RepoModel]:
        # Recursively traverse Git submodules
        # Build repository hierarchy
```

**Features**:
- Directory tree traversal
- Marker-based detection (`.chimera-lab/`)
- Environment variable fallback
- Git submodule recursion
- Repository metadata extraction

### 5. Type System (`types/`)

Pydantic models for data validation and serialization:

#### `repository.py`
```python
class RepoModel(BaseModel):
    name: str
    template: str
    path: str
    level: int
    parent: str = ""
    is_template: bool = False
    is_planned: bool = False
```

#### `issues.py`
```python
class IssueModel(BaseModel):
    title: str
    id: Optional[int] = None
    milestone: Optional[str] = None
    estimate_hours: Optional[int] = None
    is_created: bool = False

class IssueCollection(BaseModel):
    items: List[IssueModel] = []
```

#### Similar models for:
- `labels.py` - Label definitions
- `milestones.py` - Milestone definitions

## Data Flow

### Example: Creating Issues

```
User: cmr repo issues
    │
    ▼
repo.py:issues()
    │
    ├─▶ Walker.get_repo_path()  # Find repository
    │   └─▶ Filesystem traversal
    │
    ├─▶ Read ./.chimera-lab/issues.json
    │   └─▶ JSON parsing
    │
    ├─▶ IssueCollection validation
    │   └─▶ Pydantic validation
    │
    └─▶ GitHub API (future)
        └─▶ Issue creation
```

### Example: Graph Generation

```
User: cmr graph repos --output graphml
    │
    ▼
graph.py:repos(output="graphml")
    │
    ├─▶ Walker.get_repos()  # Get all repos
    │   ├─▶ Git submodule traversal
    │   └─▶ Metadata extraction
    │
    ├─▶ Build GraphML XML
    │   ├─▶ Define node keys
    │   ├─▶ Create nodes (repositories)
    │   └─▶ Create edges (relationships)
    │
    └─▶ Output XML
        └─▶ stdout
```

## Configuration System

### Environment Variables
- `CHIMERA_LAB_CLI_ORG_PATH` - Organization root path
- `CHIMERA_LAB_CLI_GITHUB_API` - GitHub API configuration

### Configuration Files
- `.chimera-lab/settings.json` - Organization defaults
- `.chimera-lab/meta.json` - Repository metadata
- `.chimera-lab/issues.json` - Issue definitions
- `.chimera-lab/milestones.json` - Milestone definitions
- `.chimera-lab/labels.json` - Label definitions

## Error Handling

### Console Output
Uses Rich for formatted error messages:
```python
from rich import print
from rich.console import Console

console = Console(stderr=True)
console.print("[red]Error message[/red]")
```

### Validation
Pydantic raises `ValidationError` for invalid data:
```python
try:
    issues = IssueCollection(items=data)
except ValidationError as e:
    console.print(f"[red]Invalid data: {e}[/red]")
    exit(1)
```

## Extension Points

### Adding New Commands

1. Create new module in `src/cmrlab/`
2. Define Typer instance
3. Implement command methods
4. Register in `app.py`:
   ```python
   from cmrlab.newmodule import newcommand
   self.add_typer(newcommand)
   ```

### Adding New Types

1. Create model in `src/cmrlab/types/`
2. Extend BaseModel
3. Define fields with types
4. Use `Config.extra = "forbid"` for strict validation

## Build System

### Package Configuration (`pyproject.toml`)

```toml
[build-system]
requires = ["setuptools", "setuptools-scm"]

[project]
name = "chimera-lab-cli"
dependencies = [...]

[project.scripts]
cmr = "cmrlab.main:main"
```

### Installation
```bash
# Development (editable)
pip install -e .

# Production
pip install .
```

## Testing Strategy

- Unit tests for individual modules
- Integration tests for command flows
- Mock filesystem for Walker tests
- Mock GitHub API for repo tests

## Performance Considerations

- Lazy loading of repositories (not all loaded at once)
- Efficient Git submodule traversal
- JSON caching for frequently accessed configs
- Rich console optimization for large outputs

## Security

- No hardcoded credentials
- Environment variables for sensitive data
- Filesystem permissions respected
- GitHub API token via `gh` CLI or environment

## Future Enhancements

- Async operations for parallel Git operations
- Plugin system for custom commands
- Configuration validation on startup
- Progress bars for long-running operations
- Caching layer for repository metadata
