# :file_folder: Copilot Instructions - chimera-lab-cli

## :book: Table of Contents

- [:file_folder: Copilot Instructions - chimera-lab-cli](./#file_folder-copilot-instructions---chimera-lab-cli)
  - [:book: Table of Contents](./#book-table-of-contents)
  - [:book: Table of content](./#book-table-of-content)
  - [:book: Table of content](./#book-table-of-content-1)
  - [:clipboard: Project Overview](./#clipboard-project-overview)
  - [:book: Tech Stack](./#book-tech-stack)
  - [:file_folder: Project Structure](./#file_folder-project-structure)
  - [:building_construction: Markdown AST Architecture](./#building_construction-markdown-ast-architecture)
    - [:building_construction: Core Components](./#building_construction-core-components)
  - [:book: Code Conventions](./#book-code-conventions)
    - [:book: Command Structure](./#book-command-structure)
    - [:book: Type Hints (Required)](./#book-type-hints-required)
    - [:book: Pydantic Models](./#book-pydantic-models)
    - [:book: Path Discovery Patterns](./#book-path-discovery-patterns)
    - [:book: Rich Output Formatting](./#book-rich-output-formatting)
    - [:book: Error Handling](./#book-error-handling)
    - [:book: Typed Header Validation (v0.4.0+)](./#book-typed-header-validation-v040)
      - [:book: Using Typed Headers](./#book-using-typed-headers)
      - [:book: Validating Headers](./#book-validating-headers)
      - [Configuration](./#configuration)
      - [:book: CLI Commands](./#book-cli-commands)
      - [:book: Important Notes](./#book-important-notes)
    - [:book: GitHub Backend Integration](./#book-github-backend-integration)
      - [:book: Using GitHub Operations](./#book-using-github-operations)
      - [:book: Backend Selection Logic](./#book-backend-selection-logic)
      - [:book: Available Backends](./#book-available-backends)
      - [:book: Checking Backend Status](./#book-checking-backend-status)
      - [:book: Error Handling](./#book-error-handling-1)
      - [:book: Implementation Notes](./#book-implementation-notes)
  - [:file_folder: Organization Structure](./#file_folder-organization-structure)
  - [:book: Command Groups](./#book-command-groups)
    - [:book: Tier 1: Organization & Repository](./#book-tier-1-organization-repository)
    - [:book: Tier 2: Unified Documentation](./#book-tier-2-unified-documentation)
    - [:book: Tier 3: Configuration & Utilities](./#book-tier-3-configuration-utilities)
  - [:hammer_and_wrench: Development Workflow](./#hammer_and_wrench-development-workflow)
    - [:hammer_and_wrench: Setup](./#hammer_and_wrench-setup)
    - [:hammer_and_wrench: Adding New Commands](./#hammer_and_wrench-adding-new-commands)
    - [:hammer_and_wrench: Testing](./#hammer_and_wrench-testing)
  - [:books: AI Agent References](./#books-ai-agent-references)
  - [:book: Best Practices](./#book-best-practices)
    - [:book: DO](./#book-do)
    - [:book: DON'T](./#book-dont)
  - [:book: Common Patterns](./#book-common-patterns)
    - [:book: Repository Discovery](./#book-repository-discovery)
    - [:book: GitHub API Call](./#book-github-api-call)
    - [:book: Rich Table Output](./#book-rich-table-output)
    - [:book: Configuration Loading](./#book-configuration-loading)
  - [:zap: Performance Tips](./#zap-performance-tips)
  - [:book: Commit Message Convention](./#book-commit-message-convention)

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
    - [Path Discovery Patterns](#path-discovery-patterns)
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
  - [Path Discovery Patterns](#path-discovery-patterns)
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
  - [:check_mark: DO](#do)
  - [:cross_mark: DON'T](#dont)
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

**Development Status**: Pre-release (no versão formal). **No backward compatibility guarantees** - breaking changes allowed during active development. Any backward compatibity should be removed as soon as possible.

## :book: Tech Stack

- **Python**: 3.8+ (type hints required)
- **CLI Framework**: Typer (command groups, decorators, arguments/options)
- **Output Formatting**: Rich (console, tables, progress bars, syntax highlighting)
- **Data Validation**: Pydantic v2 (models for issues, milestones, labels, repositories)
- **Git Operations**: GitPython + pygit2 (repository traversal, submodule handling)
- **HTTP Client**: requests (GitHub API v3)
- **XML/HTML**: lxml (documentation parsing, graph generation)
- **Build**: setuptools (editable install via `pip install -e .`)

## :file_folder: Project Structure

```carbon
src/cmrlab/
├── __init__.py          # Package version
├── app.py               # Typer app (deprecated, use cli.py)
├── cli.py               # Main CLI entry point with 8 command groups
├── commands/
│   ├── __init__.py
│   ├── cache.py         # Cache management (under utils/)
│   ├── config.py        # Configuration management
│   ├── docs.py          # Unified documentation (agents, knowledge, prompts, templates subgroups)
│   ├── graph.py         # Visual graph generation (under utils/)
│   ├── metric.py        # Statistical metrics (under utils/)
│   ├── knowledge.py     # Knowledge base (under docs/)
│   ├── org.py           # Organization operations (includes tree)
│   ├── prompts.py       # Prompt templates (under docs/)
│   ├── repo.py          # Repository operations (includes template subgroup)
│   ├── submodules.py    # Submodule management
│   ├── utils.py         # Utilities command group
│   ├── wd.py            # Working directory navigation
│   ├── ls.py            # File listing by documentation status
│   └── cd.py            # Directory navigation
└── types/
    ├── __init__.py
    ├── issues.py        # IssueModel
    ├── milestones.py    # MilestoneModel
    ├── labels.py        # LabelModel
    └── repository.py    # RepositoryModel
```

## :building_construction: Markdown AST Architecture

**NEW (2026-01-13)**: Centralized AST-based markdown parsing replaces regex patterns.

### :building_construction: Core Components

**MarkdownASTParser** (`src/cmrlab/core/markdown_ast.py`):

```python
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.ast_cache import get_ast_cache

parser = MarkdownASTParser()
cache = get_ast_cache()  # Singleton

# Parse with caching
tokens = cache.get_or_parse(file_path, content, parser)

# Extract elements
headers = parser.extract_headers(tokens)      # List[Header]
code_blocks = parser.extract_code_blocks(tokens)  # List[CodeBlock]
links = parser.extract_links(tokens)          # List[Link]
list_items = parser.extract_list_items(tokens)  # List[ListItem]
```

**Type-Safe Models** (`src/cmrlab/types/markdown.py`):

- `Header`: text, level, line, slug, emoji, raw_text
- `CodeBlock`: language, content, start_line, end_line
- `Link`: href, text, line, is_external, anchor
- `ListItem`: content, line, level, ordered, marker

**Benefits**:

- ~300 lines of regex code removed
- Headers in code blocks automatically excluded
- Content-based caching (SHA256) for performance
- Shared cache across validators (~6x speedup)
- Type-safe models replace tuples/dicts

**Migrated Validators** (use AST):

- LinkValidator, HeaderValidator, TOCValidator
- CodeBlockFormatValidator, StrictSectionValidator
- HeaderEmojiRulesValidator, SectionContentValidator

**MarkdownFixer** (`src/cmrlab/fixers/markdown_fixer.py`):

```python
fixer = MarkdownFixer()
fixer.fix_missing_language(file_path, default_language="python")
fixer.fix_header_hierarchy(file_path)
fixer.regenerate_toc(file_path)
```

**CLI Integration**:

```bash
cmr docs fix --fix-code-blocks --default-language python
cmr docs fix --fix-headers
cmr docs fix --regenerate-toc --dry-run
```

**Complete Documentation**: See [MARKDOWN_AST_ARCHITECTURE.md](../MARKDOWN_AST_ARCHITECTURE.md)

## :book: Code Conventions

### :book: Command Structure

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

### :book: Type Hints (Required)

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

### :book: Pydantic Models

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

### :book: Path Discovery Patterns

```python
from pathlib import Path
from cmrlab.core.path_resolver import PathResolver
from cmrlab.services.org_service import OrgService

# Use PathResolver for path operations
org_path = PathResolver.get_org_path()
repo_path = PathResolver.get_repo_path()

# Use OrgService for repository discovery
org_service = OrgService()
repos = org_service.get_all_repos()
```

### :book: Rich Output Formatting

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

### :book: Error Handling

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

### :book: Typed Header Validation (v0.4.0+)

**NEW in v0.4.0**: Centralized typed header validation system enforces consistent H2 header structure.

#### :book: Using Typed Headers

```python
from cmrlab.core.typed_headers import (
    get_typed_header,
    is_typed_header,
    match_variable_header,
    strip_emoji,
    TYPED_HEADERS
)

# Check if header is typed
if is_typed_header("Overview"):
    header = get_typed_header("Overview")
    print(f"{header.emoji} {header.name}")  # 🔭 Overview

# Match variable headers
var_header = match_variable_header("Step: Configure Environment")
if var_header:
    print(f"Matched: {var_header.name}")  # Step

# Strip emoji from header text
clean_text = strip_emoji("🔭 Overview")  # "Overview"
```

#### :book: Validating Headers

```python
from cmrlab.validators.typed_headers import TypedHeaderValidator
from pathlib import Path

# Validate headers in repository
validator = TypedHeaderValidator(repo_root=Path.cwd())
issues = validator.validate()

for issue in issues:
    print(f"{issue.file_path}:{issue.line_number} - {issue.message}")
```

#### Configuration

```json
{
  "validation": {
    "typed_headers": {
      "enabled": true,
      "require_emoji_prefix": true,
      "enforce_typed_headers": true,
      "allow_custom_headers": [],
      "ignored_files": ["CHANGELOG.md", "LICENSE.md"]
    }
  }
}
```

#### :book: CLI Commands

```bash
# Show configuration
cmr config headers show
cmr config headers show --verbose

# Validate headers
cmr docs headers validate README.md
cmr docs headers validate README.md --show-valid

# List typed headers
cmr docs headers list-typed
```

#### :book: Important Notes

- **Emoji Variation Selectors**: System correctly handles U+FE00-U+FE0F (⌨️, ⚠️)
- **Fixed Headers**: 28 predefined (Overview, Requirements, Tools, etc.)
- **Variable Headers**: 3 patterns (Step:, Chapter:, Guide:) allow custom text
- **H2 Only**: Only H2 headers (`##`) are validated, H1/H3+ ignored

### :book: GitHub Backend Integration

**New Architecture (v0.3.0+)**: Abstract backend pattern with pluggable implementations.

#### :book: Using GitHub Operations

```python
from cmrlab.services.github_operations_service import get_github_backend
from pathlib import Path

# Get appropriate backend (auto-selects gh CLI or API)
try:
    backend = get_github_backend(repo_path)
except RuntimeError as e:
    console.print(f"[bold red]Error:[/bold red] {e}")
    raise typer.Exit(1)

# Use backend methods (same interface regardless of implementation)
issues = backend.list_issues(state="open", labels=["bug"])
labels = backend.list_labels()
milestones = backend.list_milestones(state="open")

# Create resources
issue = backend.create_issue(
    title="Fix bug",
    body="Description",
    labels=["bug", "urgent"],
    milestone="v1.0"
)
```

#### :book: Backend Selection Logic

The system automatically selects the best backend:

1. **Environment Override**: `CHIMERA_LAB_GITHUB_BACKEND=cli|api`
2. **gh CLI**: If `gh` is installed and authenticated (`gh auth status`)
3. **API Token**: Falls back to `CHIMERA_LAB_CLI_GITHUB_API` env var
4. **Error**: Raises `RuntimeError` if neither configured

```python
# Preferred: Use gh CLI (no token management needed)
# User runs: gh auth login
# Commands automatically use GitHubCLIBackend

# Legacy: Use API token (backward compatible)
export CHIMERA_LAB_CLI_GITHUB_API=ghp_your_token_here
# Commands automatically use GitHubAPIBackend

# Force specific backend
export CHIMERA_LAB_GITHUB_BACKEND=api  # or "cli"
```

#### :book: Available Backends

**GitHubCLIBackend** (Preferred):

- Uses `gh` CLI via subprocess
- No token management (gh handles authentication)
- Commands: `gh issue`, `gh label`, `gh api` for milestones
- User-friendly error messages suggesting `gh auth login`
- Location: `src/cmrlab/services/backends/github_cli_backend.py`

**GitHubAPIBackend** (Fallback):

- Uses `requests` library with REST API
- Requires `CHIMERA_LAB_CLI_GITHUB_API` token
- Full pagination support
- Backward compatible with existing setups
- Location: `src/cmrlab/services/backends/github_api_backend.py`

#### :book: Checking Backend Status

```bash
# See which backend will be used
cmr config github status

# Verbose output with rate limits and auth details
cmr config github status --verbose
```

#### :book: Error Handling

```python
from cmrlab.services.backends.github_cli_backend import (
    GitHubCLIError,
    GitHubCLINotAuthenticatedError
)
from cmrlab.services.backends.github_api_backend import GitHubAPIError

try:
    backend = get_github_backend(repo_path)
    issues = backend.list_issues()
except GitHubCLINotAuthenticatedError:
    console.print("[yellow]Run:[/yellow] gh auth login")
    raise typer.Exit(1)
except (GitHubCLIError, GitHubAPIError) as e:
    console.print(f"[bold red]GitHub error:[/bold red] {e}")
    raise typer.Exit(1)
```

#### :book: Implementation Notes

- **Never** hardcode GitHub API URLs or tokens in code
- **Always** use `get_github_backend()` factory function
- **Prefer** gh CLI for better UX (no token management)
- **Maintain** API backend for backward compatibility
- **Handle** both authentication methods gracefully
- **Test** with both backends when adding GitHub operations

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

## :book: Command Groups

> **Current Structure (v0.3.0+)**: The CLI has 8 command groups (config, docs, ls, org, repo, submodules, utils, wd). Utils contains cache, metric, and graph subcommands with three-level nesting: `cmr utils {generation} {object} {type}`. wd and ls are top-level commands. See [CLI_REFERENCE.md](../CLI_REFERENCE.md) for complete command reference.

### :book: Tier 1: Organization & Repository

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

### :book: Tier 2: Unified Documentation

- `cmr docs list` - List all documentation files in repository
- `cmr docs check` - Validate documentation
- `cmr docs fix` - Fix documentation issues
- `cmr docs agents *` - Manage AI agent documents (moved from `cmr agents`)
- `cmr docs knowledge *` - Manage knowledge base documents (moved from `cmr knowledge`)
- `cmr docs prompts *` - Manage prompt templates (moved from `cmr prompts`)
- `cmr docs templates *` - Template-based documentation operations (format, preview, validate, apply-rules)

### :book: Tier 3: Configuration & Utilities

- `cmr config *` - Manage configurations
- `cmr utils cache *` - Cache management
- `cmr utils metric {object} {type}` - Statistical metrics and counts
  - Objects: template, repo, docs, agents
  - Types vary per object (count, distribution, overview, levels, templates, coverage, list)
- `cmr utils graph {object} {type}` - Visual graph generation
  - Objects: template, repo, docs, agents
  - Types vary per object (relation, hierarchy, structure)
  - Formats: tree, dot, png, svg
  - Agent filter: `cmr utils graph agents relation [agent]` - optional agent filter shows only relationships involving specific agent
- `cmr wd *` - Working directory navigation (top-level, not under utils)
- `cmr ls` - List files categorized by documentation status

## :hammer_and_wrench: Development Workflow

### :hammer_and_wrench: Setup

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

### :hammer_and_wrench: Adding New Commands

1. **Add to app.py** command group
2. **Create module** in `src/cmrlab/` if needed
3. **Add Pydantic models** in `src/cmrlab/types/` for data validation
4. **Use OrgService** for repository discovery
5. **Format with Rich** for output
6. **Add type hints** to all functions
7. **Write docstrings** for --help text
8. **Test manually**: `cmr <command> --help` and actual execution
9. **Update knowledge base** if introducing new patterns

### :hammer_and_wrench: Testing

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

## :book: Best Practices

### :book: DO

- Use pathlib for path operations
- Add type hints to all public functions
- Use Pydantic models for data validation
- Format output with Rich (no plain print())
- Handle errors with clear messages
- Write docstrings for all commands
- Test commands manually before committing
- Follow existing code patterns in `src/cmrlab/`
- Use environment variables for configuration
- Cache GitHub API responses when appropriate

### :book: DON'T

- Hardcode organization or repository paths
- Use plain print() statements (use Rich console)
- Skip type hints or docstrings
- Ignore error handling
- Commit without testing
- Break existing command patterns
- Store credentials in code
- Ignore GitHub API rate limits
- Create circular imports between modules

## :book: Common Patterns

### :book: Repository Discovery

```python
from cmrlab.services.org_service import OrgService

# Discover repositories using OrgService
org_service = OrgService()
repos = org_service.get_all_repos()  # Returns List[RepoModel]
for repo in repos:
    print(f"{repo.name}: {repo.path}")
    
# With filtering
filtered_repos = org_service.get_repos_by_filter(pattern=".topic")
```

### :book: GitHub API Call

```python
import requests
from cmrlab.types.issues import IssueModel

response = requests.get(url, headers=get_github_headers())
response.raise_for_status()
issues = [IssueModel.model_validate(item) for item in response.json()]
```

### :book: Rich Table Output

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

### :book: Configuration Loading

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

## :book: Commit Message Convention

```carbon
<type>: <description>

feat: add new graph templates command
fix: resolve path discovery handling issue
docs: update CLI_GUIDELINES with new patterns
chore: bump version to v0.2.0
refactor: simplify repo discovery logic
```

______________________________________________________________________

**When suggesting code**: Follow these patterns, use type hints, prefer Pydantic models, format with Rich, and handle errors gracefully. Always check existing implementations in `src/cmrlab/` before creating new patterns.
