# :book: CLI Guidelines

## :book: Table of Contents

- [:book: CLI Guidelines](#book-cli-guidelines)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:book: Table of content](#book-table-of-content)
  - [:file\_folder: Command Structure Patterns](#file_folder-command-structure-patterns)
    - [Basic Command Group](#basic-command-group)
    - [Required Parameters](#required-parameters)
  - [Naming Conventions](#naming-conventions)
    - [Command Names](#command-names)
    - [Subcommand Names](#subcommand-names)
    - [:bulb: Examples](#bulb-examples)
  - [Argument and Option Patterns](#argument-and-option-patterns)
    - [Arguments (Positional)](#arguments-positional)
    - [Options (Flags)](#options-flags)
    - [Enum Options](#enum-options)
  - [Output Formatting](#output-formatting)
    - [Rich Console](#rich-console)
    - [JSON Output](#json-output)
    - [Error Output](#error-output)
  - [Error Handling](#error-handling)
    - [Validation Errors](#validation-errors)
    - [File Not Found](#file-not-found)
    - [Git Errors](#git-errors)
  - [:wrench: Configuration and Paths](#wrench-configuration-and-paths)
    - [Using Walker](#using-walker)
    - [:wrench: Reading Configuration](#wrench-reading-configuration)
  - [Data Validation with Pydantic](#data-validation-with-pydantic)
    - [Define Models](#define-models)
    - [Use Models](#use-models)
  - [Frontmatter Handling](#frontmatter-handling)
    - [Shared Parser Utility](#shared-parser-utility)
    - [BaseDocument Loaders](#basedocument-loaders)
  - [Variable Substitution Helpers](#variable-substitution-helpers)
    - [Text Replacement](#text-replacement)
    - [Preview and Validation](#preview-and-validation)
    - [CLI Integration Tips](#cli-integration-tips)
  - [Progress Indication](#progress-indication)
    - [For Long Operations](#for-long-operations)
    - [Spinner](#spinner)
  - [Type Hints](#type-hints)
    - [Always Use Type Hints](#always-use-type-hints)
    - [Type Ignore Comments](#type-ignore-comments)
  - [:test\_tube: Testing Guidelines](#test_tube-testing-guidelines)
    - [:test\_tube: Manual Testing Checklist](#test_tube-manual-testing-checklist)
    - [Test Command Flow](#test-command-flow)
  - [:books: Documentation Requirements](#books-documentation-requirements)
    - [:books: Command Docstrings](#books-command-docstrings)
    - [Update Knowledge Base](#update-knowledge-base)
  - [:zap: Performance Best Practices](#zap-performance-best-practices)
    - [Lazy Loading](#lazy-loading)
    - [Caching](#caching)
    - [Avoid Unnecessary Git Operations](#avoid-unnecessary-git-operations)
  - [:lock: Security Considerations](#lock-security-considerations)
    - [No Hardcoded Credentials](#no-hardcoded-credentials)
    - [Validate Paths](#validate-paths)
    - [Sanitize Output](#sanitize-output)
  - [Common Patterns](#common-patterns)
    - [File Read with Validation](#file-read-with-validation)
    - [Conditional Output Format](#conditional-output-format)
  - [Anti-Patterns to Avoid](#anti-patterns-to-avoid)
    - [✗ Don't Use Generic Exceptions](#dont-use-generic-exceptions)
    - [✗ Don't Print Without Rich](#dont-print-without-rich)
    - [✗ Don't Ignore Type Hints](#dont-ignore-type-hints)
    - [✗ Don't Hardcode Paths](#dont-hardcode-paths)
  - [Review Checklist](#review-checklist)
  - [:rocket: Command Usage Examples](#rocket-command-usage-examples)
    - [:books: Documentation Validation](#books-documentation-validation)
  - [:books: Docstring Style](#books-docstring-style)
  - [Type Hints Policy](#type-hints-policy)
  - [Error Handling Standards](#error-handling-standards)
  - [CLI Command Patterns](#cli-command-patterns)
  - [:rocket: Pydantic v2 Usage](#rocket-pydantic-v2-usage)
  - [Output Formatting (Rich)](#output-formatting-rich)
  - [:electric\_plug: GitHub API Integration](#electric_plug-github-api-integration)
  - [:test\_tube: Manual Testing Checklist](#test_tube-manual-testing-checklist)

## :book: Table of content

- [Table of content](#table-of-content)
- [:book: CLI Guidelines](#book-cli-guidelines)
  - [:book: Table of content](#book-table-of-content)
  - [:file_folder: Command Structure Patterns](#filefolder-command-structure-patterns)
    - [Basic Command Group](#basic-command-group)
    - [Required Parameters](#required-parameters)
  - [Naming Conventions](#naming-conventions)
    - [Command Names](#command-names)
    - [Subcommand Names](#subcommand-names)
    - [:bulb: Examples](#bulb-examples)
  - [Argument and Option Patterns](#argument-and-option-patterns)
    - [Arguments (Positional)](#arguments-positional)
    - [Options (Flags)](#options-flags)
    - [Enum Options](#enum-options)
  - [Output Formatting](#output-formatting)
    - [Rich Console](#rich-console)
    - [JSON Output](#json-output)
    - [Error Output](#error-output)
  - [Error Handling](#error-handling)
    - [Validation Errors](#validation-errors)
    - [File Not Found](#file-not-found)
    - [Git Errors](#git-errors)
  - [:wrench: Configuration and Paths](#wrench-configuration-and-paths)
    - [Using Walker](#using-walker)
    - [:wrench: Reading Configuration](#wrench-reading-configuration)
  - [Data Validation with Pydantic](#data-validation-with-pydantic)
    - [Define Models](#define-models)
    - [Use Models](#use-models)
  - [Frontmatter Handling](#frontmatter-handling)
    - [Shared Parser Utility](#shared-parser-utility)
    - [BaseDocument Loaders](#basedocument-loaders)
  - [Variable Substitution Helpers](#variable-substitution-helpers)
    - [Text Replacement](#text-replacement)
    - [Preview and Validation](#preview-and-validation)
    - [CLI Integration Tips](#cli-integration-tips)
  - [Progress Indication](#progress-indication)
    - [For Long Operations](#for-long-operations)
    - [Spinner](#spinner)
  - [Type Hints](#type-hints)
    - [Always Use Type Hints](#always-use-type-hints)
    - [Type Ignore Comments](#type-ignore-comments)
  - [:test_tube: Testing Guidelines](#testtube-testing-guidelines)
    - [:test_tube: Manual Testing Checklist](#testtube-manual-testing-checklist)
    - [Test Command Flow](#test-command-flow)
  - [:books: Documentation Requirements](#books-documentation-requirements)
    - [:books: Command Docstrings](#books-command-docstrings)
    - [Update Knowledge Base](#update-knowledge-base)
  - [:zap: Performance Best Practices](#zap-performance-best-practices)
    - [Lazy Loading](#lazy-loading)
    - [Caching](#caching)
    - [Avoid Unnecessary Git Operations](#avoid-unnecessary-git-operations)
  - [:lock: Security Considerations](#lock-security-considerations)
    - [No Hardcoded Credentials](#no-hardcoded-credentials)
    - [Validate Paths](#validate-paths)
    - [Sanitize Output](#sanitize-output)
  - [Common Patterns](#common-patterns)
    - [File Read with Validation](#file-read-with-validation)
    - [Conditional Output Format](#conditional-output-format)
  - [Anti-Patterns to Avoid](#anti-patterns-to-avoid)
    - [✗ Don't Use Generic Exceptions](#dont-use-generic-exceptions)
    - [✗ Don't Print Without Rich](#dont-print-without-rich)
    - [✗ Don't Ignore Type Hints](#dont-ignore-type-hints)
    - [✗ Don't Hardcode Paths](#dont-hardcode-paths)
  - [Review Checklist](#review-checklist)
  - [:rocket: Command Usage Examples](#rocket-command-usage-examples)
    - [:books: Documentation Validation](#books-documentation-validation)
  - [:books: Docstring Style](#books-docstring-style)
  - [Type Hints Policy](#type-hints-policy)
  - [Error Handling Standards](#error-handling-standards)
  - [CLI Command Patterns](#cli-command-patterns)
  - [:rocket: Pydantic v2 Usage](#rocket-pydantic-v2-usage)
  - [Output Formatting (Rich)](#output-formatting-rich)
  - [:electric_plug: GitHub API Integration](#electricplug-github-api-integration)
  - [:test_tube: Manual Testing Checklist](#testtube-manual-testing-checklist)

## :book: Table of content

- [Table of content](#table-of-content)
- [Command Structure Patterns](#command-structure-patterns)
  - [Basic Command Group](#basic-command-group)
  - [Required Parameters](#required-parameters)
- [Naming Conventions](#naming-conventions)
  - [Command Names](#command-names)
  - [Subcommand Names](#subcommand-names)
  - [Examples](#examples)
- [Argument and Option Patterns](#argument-and-option-patterns)
  - [Arguments (Positional)](#arguments-positional)
  - [Options (Flags)](#options-flags)
  - [Enum Options](#enum-options)
- [Output Formatting](#output-formatting)
  - [Rich Console](#rich-console)
  - [JSON Output](#json-output)
  - [Error Output](#error-output)
- [Error Handling](#error-handling)
  - [Validation Errors](#validation-errors)
  - [File Not Found](#file-not-found)
  - [Git Errors](#git-errors)
- [Configuration and Paths](#configuration-and-paths)
  - [Using Walker](#using-walker)
  - [Reading Configuration](#reading-configuration)
- [Data Validation with Pydantic](#data-validation-with-pydantic)
  - [Define Models](#define-models)
  - [Use Models](#use-models)
- [Frontmatter Handling](#frontmatter-handling)
  - [Shared Parser Utility](#shared-parser-utility)
  - [BaseDocument Loaders](#basedocument-loaders)
- [Variable Substitution Helpers](#variable-substitution-helpers)
  - [Text Replacement](#text-replacement)
  - [Preview and Validation](#preview-and-validation)
  - [CLI Integration Tips](#cli-integration-tips)
- [Progress Indication](#progress-indication)
  - [For Long Operations](#for-long-operations)
  - [Spinner](#spinner)
- [Type Hints](#type-hints)
  - [Always Use Type Hints](#always-use-type-hints)
  - [Type Ignore Comments](#type-ignore-comments)
- [Testing Guidelines](#testing-guidelines)
  - [Manual Testing Checklist](#manual-testing-checklist)
  - [Test Command Flow](#test-command-flow)
- [Documentation Requirements](#documentation-requirements)
  - [Command Docstrings](#command-docstrings)
  - [Update Knowledge Base](#update-knowledge-base)
- [Performance Best Practices](#performance-best-practices)
  - [Lazy Loading](#lazy-loading)
  - [Caching](#caching)
  - [Avoid Unnecessary Git Operations](#avoid-unnecessary-git-operations)
- [Security Considerations](#security-considerations)
  - [No Hardcoded Credentials](#no-hardcoded-credentials)
  - [Validate Paths](#validate-paths)
  - [Sanitize Output](#sanitize-output)
- [Common Patterns](#common-patterns)
  - [File Read with Validation](#file-read-with-validation)
  - [Conditional Output Format](#conditional-output-format)
- [Anti-Patterns to Avoid](#anti-patterns-to-avoid)
  - [✗ Don't Use Generic Exceptions](#dont-use-generic-exceptions)
  - [✗ Don't Print Without Rich](#dont-print-without-rich)
  - [✗ Don't Ignore Type Hints](#dont-ignore-type-hints)
  - [✗ Don't Hardcode Paths](#dont-hardcode-paths)
- [Review Checklist](#review-checklist)
- [Command Usage Examples](#command-usage-examples)
  - [Documentation Validation](#documentation-validation)
- [Docstring Style](#docstring-style)
- [Type Hints Policy](#type-hints-policy)
- [Error Handling Standards](#error-handling-standards)
- [CLI Command Patterns](#cli-command-patterns)
- [Pydantic v2 Usage](#pydantic-v2-usage)
- [Output Formatting (Rich)](#output-formatting-rich)
- [GitHub API Integration](#github-api-integration)
- [Manual Testing Checklist](#manual-testing-checklist)

## :file_folder: Command Structure Patterns

### Basic Command Group

```python
from typer import Typer
from typing import Any

class MyCommand(Typer):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def default():  # type: ignore[reportUnusedFunction]
            """Command group description shown in --help"""

        @self.command()
        def subcommand() -> None:  # type: ignore[reportUnusedFunction]
            """Subcommand description"""
            # Implementation

mycommand = MyCommand(
    name="mycommand",
    invoke_without_command=True,
    no_args_is_help=True,
)
```

### Required Parameters

- `name`: Command name (lowercase, hyphenated)
- `invoke_without_command=True`: Allow running without subcommand
- `no_args_is_help=True`: Show help when no args provided

## Naming Conventions

### Command Names

- **Lowercase** with hyphens for multi-word: `repo`, `submodules`, `cwd`
- **Action-oriented**: `create`, `update`, `list`, `check`, `fix`
- **Short but descriptive**: Prefer `repo` over `repository`

### Subcommand Names

- **Verb-noun** pattern: `list-repos`, `create-issue`, `update-template`
- **Or just verb** if context clear: `check`, `fix`, `update`

### :bulb: Examples

```
✓ cmr repo issues
✓ cmr docs check
✓ cmr graph all
✓ cmr templates update

✗ cmr repository create-issues-from-json  # Too verbose
✗ cmr CheckDocs                            # Wrong case
✗ cmr g                                    # Too short
```

## Argument and Option Patterns

### Arguments (Positional)

```python
from typing_extensions import Annotated
from typer import Argument

@self.command()
def create(
    name: Annotated[str, Argument(help="Repository name")]
) -> None:
    """Create new repository"""
    pass
```

### Options (Flags)

```python
from typing_extensions import Annotated
from typer import Option

@self.command()
def list(
    format: Annotated[str, Option("--format", "-f", help="Output format")] = "table"
) -> None:
    """List repositories"""
    pass
```

### Enum Options

```python
from enum import Enum
from typer import Option

class OutputFormat(str, Enum):
    json = "json"
    table = "table"
    text = "text"

@self.command()
def export(
    format: OutputFormat = OutputFormat.json
) -> None:
    """Export data"""
    if format == OutputFormat.json:
        # Handle JSON output
    pass
```

## Output Formatting

### Rich Console

Always use Rich for formatted output:

```python
from rich import print
from rich.console import Console
from rich.table import Table

## Colored output

print("[green]Success![/green]")
print("[red]Error: File not found[/red]")
print("[yellow]Warning: Deprecated command[/yellow]")

## Tables

table = Table(title="Repositories")
table.add_column("Name", style="cyan")
table.add_column("Path", style="white")
table.add_row("cli.app", "/path/to/repo")

console = Console()
console.print(table)
```

### JSON Output

```python
from json import dumps

@self.command()
def export(format: str = "json") -> None:
    data = {"repos": [...]}
    if format == "json":
        print(dumps(data, indent=2))
```

### Error Output

Use stderr for errors:

```python
from rich.console import Console

console = Console(stderr=True)

if not path.exists():
    console.print(f"[red]Error: Path not found: {path}[/red]")
    exit(1)
```

## Error Handling

### Validation Errors

```python
from pydantic import ValidationError

try:
    data = IssueCollection(items=json_data)
except ValidationError as e:
    console.print(f"[red]Invalid data format:[/red]")
    console.print(e)
    exit(1)
```

### File Not Found

```python
from pathlib import Path

issues_path = Path(".chimera-lab/issues.json")
if not issues_path.is_file():
    console.print(f"[red]{issues_path} not found[/red]")
    exit(1)
```

### Git Errors

```python
from git import InvalidGitRepositoryError

try:
    repo = Repo(path)
except InvalidGitRepositoryError:
    console.print(f"[red]Not a git repository: {path}[/red]")
    exit(1)
```

## :wrench: Configuration and Paths

### Using Walker

```python
from cmrlab.walker import Walker

## Get organization path

org_path = Walker.get_org_path()
if not org_path:
    console.print("[red]Organization not found[/red]")
    exit(1)

## Get repository path

repo_path = Walker.get_repo_path()
```

### :wrench: Reading Configuration

```python
from pathlib import Path
from json import loads

config_path = Path(Walker.get_org_path()) / ".chimera-lab" / "settings.json"
if config_path.exists():
    config = loads(config_path.read_text())
```

## Data Validation with Pydantic

### Define Models

```python
from pydantic import BaseModel
from typing import Optional, List

class MyModel(BaseModel):
    """Model documentation"""
    required_field: str
    optional_field: Optional[int] = None

    class Config:
        extra = "forbid"  # Reject unknown fields

class MyCollection(BaseModel):
    items: List[MyModel] = []
```

### Use Models

```python
from json import loads

data = loads(file_path.read_text())
collection = MyCollection(items=data)

## Iterate validated data

for item in collection.items:
    print(item.required_field)
```

## Frontmatter Handling

### Shared Parser Utility

- Parse markdown metadata with `cmrlab.utils.frontmatter.FrontmatterParser` instead of ad-hoc YAML loaders.
- Use `required_fields` to guarantee the presence of keys such as `name`, `description`, or `version`.
- Catch `FrontmatterError` (or child classes like `FrontmatterMissingError`) near the CLI boundary and convert them to Rich error output.

```python
from pathlib import Path
from cmrlab.utils.frontmatter import FrontmatterError, FrontmatterParser

try:
  parse_result = FrontmatterParser.extract(
    Path(path).read_text(),
    strict=True,
    required_fields=("name", "version"),
  )
except FrontmatterError as exc:
  console.print(f"[bold red]Frontmatter error:[/bold red] {exc}")
  raise typer.Exit(1)
```

### BaseDocument Loaders

- Prefer `BaseDocument.from_file()` (or a subclass such as `AgentDocument`) to hydrate objects that already include `frontmatter`, `content`, and `DocumentStatus`.
- Pass the desired status and strictness so downstream sync logic understands whether a document is org-provided or local.

```python
from cmrlab.types.agents import AgentDocument, DocumentStatus

agent = AgentDocument.from_file(
  file_path=agent_path,
  status=DocumentStatus.INSTALLED,
  required_fields=("name", "description", "version"),
)

if agent.frontmatter.is_newer_than("1.4.0"):
  console.print("[green]Update available[/green]")
```

## Variable Substitution Helpers

### Text Replacement

- Build a `VariableContext` via `VariableContext.from_configs()` using org, repo, and env data.
- Call `cmrlab.utils.substitution.substitute_text()` to obtain a `SubstitutionResult` with resolved/unresolved counts and the modified text.

```python
import os

from cmrlab.types.variables import VariableContext
from cmrlab.utils.substitution import substitute_text

context = VariableContext.from_configs(org_config, repo_config, dict(os.environ))
result = substitute_text(content, context)

if result.has_unresolved() and not force:
  for variable in result.unresolved_variables:
    console.print(f"  - {variable.raw}")
  raise typer.Exit(1)
```

### Preview and Validation

- Use `substitute_text_with_changes()` or `preview_substitution()` when implementing `--preview`/`--dry-run` flows so you can show per-variable diffs.
- For lint-only commands, call `validate_text()` to transform substitution stats into a `ValidationResult` without modifying the file.

```python
from cmrlab.utils.substitution import validate_text

validation = validate_text(content, context, file_path=path)
if not validation.valid:
  console.print(f"[yellow]Undefined variables in {path.name}[/yellow]")
  for variable in validation.undefined_variables:
    console.print(f"  - {variable.raw}")
```

### CLI Integration Tips

- Substitute once per file, then reuse the same `SubstitutionResult` for logging, backup decisions, and writes.
- Skip file writes when `result.substituted_text == result.original_text` to keep diffs clean.
- When exposing `--force`, only bypass unresolved-variable checks—never suppress parser errors.

## Progress Indication

### For Long Operations

```python
from rich.progress import track

repos = Walker.get_repos()
for repo in track(repos, description="Processing..."):
    # Process repository
    pass
```

### Spinner

```python
from rich.console import Console

console = Console()
with console.status("[bold green]Fetching data..."):
    # Long operation
    data = fetch_data()
```

## Type Hints

### Always Use Type Hints

```python
from typing import List, Optional, Dict, Any
from pathlib import Path

def process_repos(
    path: Path,
    level: int = 1,
    filter_planned: bool = False
) -> List[RepoModel]:
    """Process repositories at path"""
    repos: List[RepoModel] = []
    # Implementation
    return repos
```

### Type Ignore Comments

For Typer command decorators:

```python
@self.command()
def mycommand() -> None:  # type: ignore[reportUnusedFunction]
    """Command not directly called, suppress warning"""
    pass
```

## :test_tube: Testing Guidelines

### :test_tube: Manual Testing Checklist

- [ ] Command appears in `--help`
- [ ] Required arguments validated
- [ ] Optional arguments work with defaults
- [ ] Error messages are clear and actionable
- [ ] Output is properly formatted
- [ ] Works with and without environment variables
- [ ] Handles missing files gracefully

### Test Command Flow

```bash

## :sos: Test help

cmr mycommand --help

## Test with minimal args

cmr mycommand required_arg

## Test with all options

cmr mycommand required_arg --option value

## Test error cases

cmr mycommand invalid_arg  # Should show clear error
```

## :books: Documentation Requirements

### :books: Command Docstrings

```python
@self.command()
def create(name: str, template: str = "default") -> None:
    """Create new repository from template.
    
    Creates a new repository with the specified name using
    the given template. If no template is specified, uses
    the default template.
    
    Args:
        name: Repository name with suffix (e.g., 'my-app.app')
        template: Template name (default: 'default')
    """
    pass
```

### Update Knowledge Base

When adding new commands, update:

- `.github/knowledge/commands.knowledge.md`
- `.github/README.md` (if major feature)

## :zap: Performance Best Practices

### Lazy Loading

```python

## Don't load all repos upfront

repos = Walker.get_repos()  # Only when needed

## Use generators for large datasets

def iter_repos():
    for repo in repos:
        yield process_repo(repo)
```

### Caching

```python
from functools import lru_cache

@lru_cache(maxsize=1)
def get_org_config():
    """Cache organization config"""
    return loads(config_path.read_text())
```

### Avoid Unnecessary Git Operations

```python

## Don't open Git repo if not needed

if only_checking_path:
    # Just use filesystem
    if path.exists():
        pass
else:
    # Only then use Git
    repo = Repo(path)
```

## :lock: Security Considerations

### No Hardcoded Credentials

```python

## ✗ Bad

GITHUB_TOKEN = "ghp_xxxxx"

## ✓ Good

from os import getenv
GITHUB_TOKEN = getenv("CHIMERA_LAB_CLI_GITHUB_API")
```

### Validate Paths

```python
from pathlib import Path

def safe_path(user_input: str) -> Path:
    """Validate and resolve path"""
    path = Path(user_input).resolve()
    
    # Check for path traversal
    if ".." in str(path):
        raise ValueError("Invalid path")
    
    return path
```

### Sanitize Output

```python

## Escape shell characters if using subprocess

from shlex import quote

safe_arg = quote(user_input)
```

## Common Patterns

### File Read with Validation

```python
from pathlib import Path
from json import loads
from pydantic import ValidationError

def read_config(path: Path) -> MyModel:
    """Read and validate configuration file"""
    if not path.exists():
        console.print(f"[red]File not found: {path}[/red]")
        exit(1)
    
    try:
        data = loads(path.read_text())
        return MyModel(**data)
    except ValidationError as e:
        console.print(f"[red]Invalid format: {e}[/red]")
        exit(1)
    except Exception as e:
        console.print(f"[red]Error reading file: {e}[/red]")
        exit(1)
```

### Conditional Output Format

```python
from enum import Enum

class OutputFormat(str, Enum):
    json = "json"
    table = "table"

def output_repos(repos: List[RepoModel], format: OutputFormat):
    if format == OutputFormat.json:
        print(dumps([r.dict() for r in repos], indent=2))
    elif format == OutputFormat.table:
        table = Table(title="Repositories")
        table.add_column("Name")
        for repo in repos:
            table.add_row(repo.name)
        Console().print(table)
```

## Anti-Patterns to Avoid

### ✗ Don't Use Generic Exceptions

```python

## Bad

try:
    do_something()
except:  # Too broad
    pass
```

### ✗ Don't Print Without Rich

```python

## Bad

print("Error: Something went wrong")  # Plain print

## Good

print("[red]Error: Something went wrong[/red]")  # Rich formatting
```

### ✗ Don't Ignore Type Hints

```python

## Bad

def process(data):  # Missing types
    pass

## Good

def process(data: Dict[str, Any]) -> List[str]:
    pass
```

### ✗ Don't Hardcode Paths

```python
# Bad
config = "/home/user/.chimera-lab/config.json"

# Good
from cmrlab.types.config import get_org_config_path
config = get_org_config_path()  # Returns .chimera-lab/settings.json
```

## Review Checklist

Before submitting changes:

- [ ] Type hints on all functions
- [ ] Docstrings on public functions
- [ ] Error handling with clear messages
- [ ] Rich formatting for output
- [ ] Pydantic validation for data
- [ ] Walker for path resolution
- [ ] No hardcoded paths or credentials
- [ ] Commands work with `--help`
- [ ] Updated knowledge base
- [ ] Manual testing completed

## :rocket: Command Usage Examples

### :books: Documentation Validation

**Basic check**:

```bash

## Check current repository

cmr docs check

## Check specific path

cmr docs check /path/to/repository
```

**Strict mode (fail on warnings)**:

```bash

## Exit with error if any warnings found

cmr docs check --strict
```

**External link validation**:

```bash

## Validate HTTP/HTTPS links are reachable

cmr docs check --check-external
```

**Common validation scenarios**:

```bash

## Pre-commit validation

cmr docs check --strict

## :tada: Full validation before release

cmr docs check --check-external --strict

## CI/CD pipeline check

cmr docs check || echo "Documentation validation failed"
```

**Understanding output**:

- **ERROR** - Must be fixed (missing files, broken links, missing headers)
- **WARNING** - Should be addressed (style issues, missing emojis, template matches)
- **Relative paths** - Shown from execution directory for easy navigation
- **Line numbers** - When available, pinpoints exact location

## :books: Docstring Style

Use Google-style docstrings for all public modules, classes, and functions.

Example:

```python
def fetch_issues(owner: str, repo: str) -> list[IssueModel]:
    """Fetch issues from GitHub.

    Args:
        owner: GitHub organization or username.
        repo: Repository name.

    Returns:
        Validated list of `IssueModel` items.

    Raises:
        ValueError: If API token is not configured.
        requests.HTTPError: If the GitHub API request fails.
    """
    ...
```

- Keep one-line summaries imperative; include Args/Returns/Raises.
- Avoid implementation details in docstrings; focus on contract.

## Type Hints Policy

- Require 100% type hints for all public APIs.
- Prefer `list[str]`, `dict[str, Any]` syntax (PEP 585) when available.
- For Typer parameters, use `typing_extensions.Annotated` with `Argument`/`Option`.

Example:

```python
from typing_extensions import Annotated
from typer import Argument, Option

def check(
    path: Annotated[str, Argument(help="Path to check")] = ".",
    strict: Annotated[bool, Option("--strict", help="Fail on warnings")] = False,
) -> None:
    ...
```

- Pydantic v2: use `ConfigDict`, `model_validate()`, and `Field(default_factory=list)` for collections.

## Error Handling Standards

- Define domain exceptions and catch them at command boundaries.

```python
class ChimeraLabError(Exception):
    pass

class RepositoryNotFoundError(ChimeraLabError):
    pass

class ConfigurationError(ChimeraLabError):
    pass
```

- Display user-facing errors with Rich; exit via `typer.Exit(1)` when appropriate.
- Avoid broad `except:`; log unexpected exceptions clearly.

## CLI Command Patterns

- Group commands by domain: `cwd`, `repo`, `docs`, `org`, `graph`, `rules`, `templates`, `tree`.
- Use `invoke_without_command=True` and `no_args_is_help=True` for groups.
- Resolve paths via `Walker`; never hardcode organization paths.
- Config precedence: env vars → `.chimera-lab/settings.json` → defaults.
- Provide concise `--help` descriptions and examples.

## :rocket: Pydantic v2 Usage

- Use `ConfigDict(extra="ignore")` to accept superset inputs.
- Validate external data via `Model.model_validate(raw)`.
- Prefer immutable models only when helpful; otherwise use defaults.

## Output Formatting (Rich)

- Use Rich for all output; avoid plain `print()`.
- Tables: consistent columns and styles; keep data concise.
- JSON output: serialize validated models with `indent=2`.

## :electric_plug: GitHub API Integration

- Encapsulate API calls in a client; read token from `CHIMERA_LAB_CLI_GITHUB_API`.
- Handle rate limits and network errors with actionable messages.
- Cache responses in `.chimera-lab/*.json` when appropriate.

## :test_tube: Manual Testing Checklist

- `--help` renders correctly for groups and commands.
- Required args validate; options have sensible defaults.
- Errors are actionable and color-coded.
- Commands operate correctly with and without environment variables.
