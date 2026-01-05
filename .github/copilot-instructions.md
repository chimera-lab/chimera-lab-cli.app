# Copilot Instructions - chimera-lab-cli

## :book: Table of Contents

- [Copilot Instructions - chimera-lab-cli](#copilot-instructions---chimera-lab-cli)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Project Overview](#clipboard-project-overview)
  - [Tech Stack](#tech-stack)
  - [:file_folder: Project Structure](#filefolder-project-structure)
  - [Code Conventions](#code-conventions)
    - [:file_folder: Command Structure](#filefolder-command-structure)
    - [Type Hints (Required)](#type-hints-required)
    - [Pydantic Models](#pydantic-models)
    - [Walker Pattern (Path Discovery)](#walker-pattern-path-discovery)
    - [Rich Output Formatting](#rich-output-formatting)
    - [Error Handling](#error-handling)
    - [:electric_plug: GitHub API Integration](#electricplug-github-api-integration)
  - [:file_folder: Organization Structure](#filefolder-organization-structure)
  - [Command Groups](#command-groups)
    - [Tier 1: Organization & Repository](#tier-1-organization-repository)
    - [:books: Tier 2: Documentation & Automation](#books-tier-2-documentation-automation)
    - [Tier 3: Visualization & Utilities](#tier-3-visualization-utilities)
  - [:hammer_and_wrench: Development Workflow](#hammerandwrench-development-workflow)
    - [:gear: Setup](#gear-setup)
    - [Adding New Commands](#adding-new-commands)
    - [:test_tube: Testing](#testtube-testing)
  - [:books: AI Agent References](#books-ai-agent-references)
  - [Best Practices](#best-practices)
    - [:check_mark_button: DO](#do)
    - [:cross_mark: DON'T](#dont)
  - [Common Patterns](#common-patterns)
    - [Repository Discovery](#repository-discovery)
    - [:electric_plug: GitHub API Call](#electricplug-github-api-call)
    - [Rich Table Output](#rich-table-output)
    - [:wrench: Configuration Loading](#wrench-configuration-loading)
  - [:zap: Performance Tips](#zap-performance-tips)
  - [Commit Message Convention](#commit-message-convention)

## :book: Table of content

- [Table of content](#table-of-content)
- [Copilot Instructions - chimera-lab-cli](#copilot-instructions---chimera-lab-cli)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Project Overview](#clipboard-project-overview)
  - [Tech Stack](#tech-stack)
  - [:file_folder: Project Structure](#filefolder-project-structure)
  - [Code Conventions](#code-conventions)
    - [:file_folder: Command Structure](#filefolder-command-structure)
    - [Type Hints (Required)](#type-hints-required)
    - [Pydantic Models](#pydantic-models)
    - [Walker Pattern (Path Discovery)](#walker-pattern-path-discovery)
    - [Rich Output Formatting](#rich-output-formatting)
    - [Error Handling](#error-handling)
    - [:electric_plug: GitHub API Integration](#electricplug-github-api-integration)
  - [:file_folder: Organization Structure](#filefolder-organization-structure)
  - [Command Groups](#command-groups)
    - [Tier 1: Organization & Repository](#tier-1-organization-repository)
    - [:books: Tier 2: Documentation & Automation](#books-tier-2-documentation-automation)
    - [Tier 3: Visualization & Utilities](#tier-3-visualization-utilities)
  - [:hammer_and_wrench: Development Workflow](#hammerandwrench-development-workflow)
    - [:gear: Setup](#gear-setup)
    - [Adding New Commands](#adding-new-commands)
    - [:test_tube: Testing](#testtube-testing)
  - [:books: AI Agent References](#books-ai-agent-references)
  - [Best Practices](#best-practices)
    - [:check_mark_button: DO](#do)
    - [:cross_mark: DON'T](#dont)
  - [Common Patterns](#common-patterns)
    - [Repository Discovery](#repository-discovery)
    - [:electric_plug: GitHub API Call](#electricplug-github-api-call)
    - [Rich Table Output](#rich-table-output)
    - [:wrench: Configuration Loading](#wrench-configuration-loading)
  - [:zap: Performance Tips](#zap-performance-tips)
  - [Commit Message Convention](#commit-message-convention)

## :book: Table of content

- [Table of content](#table-of-content)
- [Project Overview](#project-overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Code Conventions](#code-conventions)
  - [Command Structure](#command-structure)
  - [Type Hints (Required)](#type-hints-required)
  - [Pydantic Models](#pydantic-models)
  - [Walker Pattern (Path Discovery)](#walker-pattern-path-discovery)
  - [Rich Output Formatting](#rich-output-formatting)
  - [Error Handling](#error-handling)
  - [GitHub API Integration](#github-api-integration)
- [Organization Structure](#organization-structure)
- [Command Groups](#command-groups)
  - [Tier 1: Organization & Repository](#tier-1-organization-repository)
  - [Tier 2: Documentation & Automation](#tier-2-documentation-automation)
  - [Tier 3: Visualization & Utilities](#tier-3-visualization-utilities)
- [Development Workflow](#development-workflow)
  - [Setup](#setup)
  - [Adding New Commands](#adding-new-commands)
  - [Testing](#testing)
- [AI Agent References](#ai-agent-references)
- [Best Practices](#best-practices)
  - [✅ DO](#do)
  - [❌ DON'T](#dont)
- [Common Patterns](#common-patterns)
  - [Repository Discovery](#repository-discovery)
  - [GitHub API Call](#github-api-call)
  - [Rich Table Output](#rich-table-output)
  - [Configuration Loading](#configuration-loading)
- [Performance Tips](#performance-tips)
- [Commit Message Convention](#commit-message-convention)

## :clipboard: Project Overview

**chimera-lab-cli** is a Python CLI tool for managing chimera-lab organizations, repositories, documentation, templates, and automation rules. It provides a unified interface to work with multi-repository projects organized by semantic suffixes.

**Primary Purpose**:

- Discover and manage repositories across chimera-lab organizations
- Create and manage GitHub issues, milestones, and labels
- Generate documentation and GraphML visualizations
- Apply templates and enforce organizational rules
- Navigate complex repository hierarchies with submodules

## Tech Stack

- **Python**: 3.8+ (type hints required)
- **CLI Framework**: Typer (command groups, decorators, arguments/options)
- **Output Formatting**: Rich (console, tables, progress bars, syntax highlighting)
- **Data Validation**: Pydantic v2 (models for issues, milestones, labels, repositories)
- **Git Operations**: GitPython + pygit2 (repository traversal, submodule handling)
- **HTTP Client**: requests (GitHub API v3)
- **XML/HTML**: lxml (documentation parsing, graph generation)
- **Build**: setuptools (editable install via `pip install -e .`)

## :file_folder: Project Structure

```
src/cmrlab/
├── __init__.py          # Package version
├── app.py               # Typer app (deprecated, use cli.py)
├── cli.py               # Main CLI entry point with 7 command groups
├── commands/
│   ├── __init__.py
│   ├── agents.py        # Agent management (under docs/)
│   ├── cache.py         # Cache management (under utils/)
│   ├── config.py        # Configuration management
│   ├── docs.py          # Unified documentation (agents, knowledge, prompts, templates subgroups)
│   ├── graph.py         # Graph analytics (under utils/)
│   ├── knowledge.py     # Knowledge base (under docs/)
│   ├── org.py           # Organization operations (includes tree)
│   ├── prompts.py       # Prompt templates (under docs/)
│   ├── repo.py          # Repository operations (includes template subgroup)
│   ├── submodules.py    # Submodule management
│   ├── template.py      # Template class (legacy, kept for TemplateService compatibility)
│   ├── utils.py         # Utilities command group
│   └── wd.py            # Working directory (under utils/)
└── types/
    ├── __init__.py
    ├── issues.py        # IssueModel
    ├── milestones.py    # MilestoneModel
    ├── labels.py        # LabelModel
    └── repository.py    # RepositoryModel
```

## Code Conventions

### :file_folder: Command Structure

**Pattern** (all commands follow this):

```python
import typer
from cmrlab.utils.console import console

app = typer.Typer()

@app.command()
def command_name(
    arg: str = typer.Argument(..., help="Required argument description"),
    option: str = typer.Option(None, "--opt", help="Optional parameter"),
    flag: bool = typer.Option(False, "--flag", help="Boolean flag")
):
    """
    Command description shown in --help.
    """
    
    Detailed explanation if needed.
    """
    try:
        # Implementation with Rich output
        console.print("[bold green]Success:[/bold green] Operation completed")
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)
```

### Type Hints (Required)

```python
from pathlib import Path
from typing import Optional, Dict, List
from cmrlab.types.issues import IssueModel

def process_issues(
    repo_path: Path,
    filter_labels: Optional[List[str]] = None
) -> Dict[str, IssueModel]:
    """All public functions must have type hints and docstrings."""
    pass
```

### Pydantic Models

```python
from pydantic import BaseModel, Field, ConfigDict

class IssueModel(BaseModel):
    """GitHub issue representation."""
    model_config = ConfigDict(extra='ignore')
    
    number: int
    title: str
    state: str
    labels: List[str] = Field(default_factory=list)
```

**Usage**:

```python
issue = IssueModel.model_validate(github_api_response)
```

### Walker Pattern (Path Discovery)

```python
from cmrlab.walker import Walker
from pathlib import Path

## Initialize Walker with organization root

walker = Walker(Path("/path/to/chimera-lab.org"))

## Discover all repositories

repos = walker.discover_repositories()  # Returns Dict[str, Path]

## Never hardcode paths - always use Walker

```

### Rich Output Formatting

```python
from cmrlab.utils.console import console  # Uses ConsoleWithEmojiSupport
from rich.table import Table
from rich.syntax import Syntax

## Colored messages with emoji shortcodes

console.print("[bold green]:check_mark: Success[/bold green]")
console.print("[yellow]:warning: Warning[/yellow]")
console.print("[bold red]:cross_mark: Error[/bold red]")

## Tables with emojis

table = Table(title="Issues")
table.add_column("Number", style="cyan")
table.add_column("Status", style="magenta")
table.add_row("42", ":check_mark: Completed")
console.print(table)

## Code highlighting

code = Syntax(python_code, "python", theme="monokai")
console.print(code)
```

**Important**: Always use emoji **shortcodes** (e.g., `:check_mark:`) instead of native emoji characters (e.g., `✓`). The `ConsoleWithEmojiSupport` class automatically converts shortcodes to native emojis for display. See [EMOJI_POLICY.md](./EMOJI_POLICY.md) for details.

### Error Handling

```python
import typer
from cmrlab.utils.console import console

try:
    result = risky_operation()
except FileNotFoundError as e:
    console.print(f"[bold red]Error:[/bold red] File not found: {e}")
    raise typer.Exit(1)
except Exception as e:
    console.print(f"[bold red]Unexpected error:[/bold red] {e}")
    raise typer.Exit(1)
```

### :electric_plug: GitHub API Integration

```python
import os
import requests
from typing import Optional

def get_github_headers() -> dict:
    """Get GitHub API headers with token from environment."""
    token = os.getenv("CHIMERA_LAB_CLI_GITHUB_API")
    if not token:
        raise ValueError("CHIMERA_LAB_CLI_GITHUB_API environment variable not set")
    return {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }

def fetch_issues(owner: str, repo: str) -> list:
    """Fetch issues from GitHub API."""
    url = f"https://api.github.com/repos/{owner}/{repo}/issues"
    response = requests.get(url, headers=get_github_headers())
    response.raise_for_status()
    return response.json()
```

## :file_folder: Organization Structure

**Suffix-Based Naming Convention**:

- `.topic` - Knowledge areas, research, documentation collections
- `.project` - Concrete implementations with deliverables
- `.app` - Standalone applications (web, mobile, desktop, CLI)
- `.package` - Reusable libraries/packages
- `.scaffold` - Project templates and generators
- `.template` - Reusable document/code templates
- `.overview` - High-level summaries and guides

**Repository Metadata** (`.chimera-lab/` directory):

- `settings.json` - Repository configuration
- `meta.json` - Metadata (description, tags, authors)
- `issues.json` - Cached issues data
- `milestones.json` - Cached milestones data

**Environment Variables**:

- `CHIMERA_LAB_CLI_ORG_PATH` - Organization root path
- `CHIMERA_LAB_CLI_GITHUB_API` - GitHub API token

## Command Groups

> **Current Structure (v0.3.0+)**: The CLI has 6 logical command groups. Template commands moved to `cmr repo template`. See [CLI_REFERENCE.md](../CLI_REFERENCE.md) for complete command reference.

### Tier 1: Organization & Repository

- `cmr org list` - List all repositories (supports table, json, tree, graphml output)
- `cmr org topic` - Show topic repositories with hierarchy
- `cmr org tree` - Display repository hierarchy tree (moved from `cmr graph tree`)
- `cmr repo issues` - Manage issues
- `cmr repo milestones` - Manage milestones
- `cmr repo labels` - Manage labels
- `cmr repo template list` - List files in current repository's template
- `cmr repo template reset` - Reset documentation from template
- `cmr repo template update` - Apply template manifest to repository
- `cmr repo template validate` - Validate template file synchronization
- `cmr submodules *` - Submodule operations

### Tier 2: Unified Documentation

- `cmr docs list` - List all documentation files in repository
- `cmr docs check` - Validate documentation
- `cmr docs fix` - Fix documentation issues
- `cmr docs agents *` - Manage AI agent documents (moved from `cmr agents`)
- `cmr docs knowledge *` - Manage knowledge base documents (moved from `cmr knowledge`)
- `cmr docs prompts *` - Manage prompt templates (moved from `cmr prompts`)
- `cmr docs templates *` - Template-based documentation operations (format, preview, validate, apply-rules)

### Tier 3: Configuration & Utilities

- `cmr config *` - Manage configurations
- `cmr utils cache *` - Cache management (moved from `cmr cache`)
- `cmr utils wd *` - Working directory navigation (moved from `cmr wd`)
- `cmr utils graph template` - Template usage statistics (moved from `cmr graph template`)

## :hammer_and_wrench: Development Workflow

### :gear: Setup

```bash

## Create virtual environment

python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

## :inbox_tray: Install editable

pip install -e .

## Test

cmr --help
```

### Adding New Commands

1. **Add to app.py** command group
1. **Create module** in `src/cmrlab/` if needed
1. **Add Pydantic models** in `src/cmrlab/types/` for data validation
1. **Use Walker** for path discovery
1. **Format with Rich** for output
1. **Add type hints** to all functions
1. **Write docstrings** for --help text
1. **Test manually**: `cmr <command> --help` and actual execution
1. **Update knowledge base** if introducing new patterns

### :test_tube: Testing

```bash

## :inbox_tray: Manual testing with editable install

cmr <command> <args> <options>

## :sos: Verify help text

cmr <command> --help

## Test error cases

cmr <command> --invalid-flag
```

## :books: AI Agent References

This repository uses AI agents for development coordination:

- **prompt-engineer** - Creates and maintains agents/prompts
- **project-manager** - Coordinates features, releases, versioning
- **cli-developer** - Implements commands and modules
- **python-architect** - Designs architecture and types
- **technical-writer** - Maintains documentation
- **repository-manager** - Manages git operations and GitHub

**Knowledge Base** (`.github/knowledge/`):

- `system.knowledge.md` - CLI architecture and configuration
- `commands.knowledge.md` - Command reference
- `organization.knowledge.md` - Organization structure
- `repository.knowledge.md` - Repository management
- `automation.knowledge.md` - Rules and templates

**Detailed Docs** (`.github/docs/`):

- `ARCHITECTURE.md` - Technical architecture
- `DEVELOPMENT.md` - Development workflow
- `CLI_GUIDELINES.md` - CLI coding standards
- `ORGANIZATION_STRUCTURE.md` - Organization conventions

## Best Practices

### ✅ DO

- Use Walker for all path discovery
- Add type hints to all public functions
- Use Pydantic models for data validation
- Format output with Rich (no plain print())
- Handle errors with clear messages
- Write docstrings for all commands
- Test commands manually before committing
- Follow existing code patterns in `src/cmrlab/`
- Use environment variables for configuration
- Cache GitHub API responses when appropriate

### ❌ DON'T

- Hardcode organization or repository paths
- Use plain print() statements (use Rich console)
- Skip type hints or docstrings
- Ignore error handling
- Commit without testing
- Break existing command patterns
- Store credentials in code
- Ignore GitHub API rate limits
- Create circular imports between modules

## Common Patterns

### Repository Discovery

```python
from cmrlab.walker import Walker
from pathlib import Path

walker = Walker(Path.cwd())
repos = walker.discover_repositories()
for name, path in repos.items():
    print(f"{name}: {path}")
```

### :electric_plug: GitHub API Call

```python
import requests
from cmrlab.types.issues import IssueModel

response = requests.get(url, headers=get_github_headers())
response.raise_for_status()
issues = [IssueModel.model_validate(item) for item in response.json()]
```

### Rich Table Output

```python
from cmrlab.utils.console import console
from rich.table import Table

table = Table(title="Results")
table.add_column("Name", style="cyan")
table.add_column("Value", style="magenta")
for item in items:
    table.add_row(item.name, item.value)
console.print(table)
```

### :wrench: Configuration Loading

```python
from pathlib import Path
import json

def load_settings(repo_path: Path) -> dict:
    """Load .chimera-lab/settings.json if exists."""
    settings_file = repo_path / ".chimera-lab" / "settings.json"
    if settings_file.exists():
        return json.loads(settings_file.read_text())
    return {}
```

## :zap: Performance Tips

- Cache GitHub API responses to avoid rate limits
- Use `.chimera-lab/issues.json` and `.chimera-lab/milestones.json` for caching
- Lazy-load repositories (don't process all at once)
- Use Rich progress bars for long operations
- Handle large organization hierarchies efficiently

## Commit Message Convention

```
<type>: <description>

feat: add new graph templates command
fix: resolve Walker symlink handling issue
docs: update CLI_GUIDELINES with new patterns
chore: bump version to v0.2.0
refactor: simplify repo discovery logic
```

______________________________________________________________________

**When suggesting code**: Follow these patterns, use type hints, prefer Pydantic models, format with Rich, and handle errors gracefully. Always check existing implementations in `src/cmrlab/` before creating new patterns.
