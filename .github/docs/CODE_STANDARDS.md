# :test_tube: Code Standards & Testing Guidelines

## :book: Table of Contents

- [:test\_tube: Code Standards & Testing Guidelines](#test_tube-code-standards-testing-guidelines)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:book: Table of content](#book-table-of-content)
  - [Python Code Standards](#python-code-standards)
    - [PEP 8 Compliance](#pep-8-compliance)
    - [Type Hints (100% Required)](#type-hints-100-required)
    - [:books: Docstrings (Google Style)](#books-docstrings-google-style)
    - [Naming Conventions](#naming-conventions)
  - [Error Handling Standards](#error-handling-standards)
    - [Custom Exceptions](#custom-exceptions)
    - [Error Handling Pattern](#error-handling-pattern)
    - [Exit Codes](#exit-codes)
  - [Pydantic v2 Models](#pydantic-v2-models)
    - [Model Definition](#model-definition)
    - [:rocket: Validation & Usage](#rocket-validation-usage)
  - [:test\_tube: Testing Framework & Guidelines](#test_tube-testing-framework-guidelines)
    - [:gear: Setup](#gear-setup)
    - [:file\_folder: Project Structure](#file_folder-project-structure)
    - [Test Fixtures](#test-fixtures)
    - [:test\_tube: Unit Tests](#test_tube-unit-tests)
    - [:test\_tube: CLI Command Tests](#test_tube-cli-command-tests)
    - [:electric\_plug: GitHub API Mocking](#electric_plug-github-api-mocking)
    - [Coverage Targets](#coverage-targets)
    - [:test\_tube: Manual Testing Checklist](#test_tube-manual-testing-checklist)
  - [:wrench: CI/CD Configuration](#wrench-cicd-configuration)
    - [GitHub Actions](#github-actions)
    - [Pre-commit Hooks](#pre-commit-hooks)
  - [Code Review Checklist](#code-review-checklist)
  - [Best Practices Summary](#best-practices-summary)
    - [:check\_mark: DO](#check_mark-do)
    - [:cross\_mark: DON'T](#cross_mark-dont)
  - [:books: References](#books-references)

## :book: Table of content

- [Table of content](#table-of-content)
- [:test_tube: Code Standards & Testing Guidelines](#testtube-code-standards-testing-guidelines)
  - [:book: Table of content](#book-table-of-content)
  - [Python Code Standards](#python-code-standards)
    - [PEP 8 Compliance](#pep-8-compliance)
    - [Type Hints (100% Required)](#type-hints-100-required)
    - [:books: Docstrings (Google Style)](#books-docstrings-google-style)
    - [Naming Conventions](#naming-conventions)
  - [Error Handling Standards](#error-handling-standards)
    - [Custom Exceptions](#custom-exceptions)
    - [Error Handling Pattern](#error-handling-pattern)
    - [Exit Codes](#exit-codes)
  - [Pydantic v2 Models](#pydantic-v2-models)
    - [Model Definition](#model-definition)
    - [:rocket: Validation & Usage](#rocket-validation-usage)
  - [:test_tube: Testing Framework & Guidelines](#testtube-testing-framework-guidelines)
    - [:gear: Setup](#gear-setup)
    - [:file_folder: Project Structure](#filefolder-project-structure)
    - [Test Fixtures](#test-fixtures)
    - [:test_tube: Unit Tests](#testtube-unit-tests)
    - [:test_tube: CLI Command Tests](#testtube-cli-command-tests)
    - [:electric_plug: GitHub API Mocking](#electricplug-github-api-mocking)
    - [Coverage Targets](#coverage-targets)
    - [:test_tube: Manual Testing Checklist](#testtube-manual-testing-checklist)
  - [:wrench: CI/CD Configuration](#wrench-cicd-configuration)
    - [GitHub Actions](#github-actions)
    - [Pre-commit Hooks](#pre-commit-hooks)
  - [Code Review Checklist](#code-review-checklist)
  - [Best Practices Summary](#best-practices-summary)
    - [:check_mark_button: DO](#do)
    - [:cross_mark: DON'T](#dont)
  - [:books: References](#books-references)

## :book: Table of content

- [Table of content](#table-of-content)
- [Python Code Standards](#python-code-standards)
  - [PEP 8 Compliance](#pep-8-compliance)
  - [Type Hints (100% Required)](#type-hints-100-required)
  - [Docstrings (Google Style)](#docstrings-google-style)
  - [Naming Conventions](#naming-conventions)
- [Error Handling Standards](#error-handling-standards)
  - [Custom Exceptions](#custom-exceptions)
  - [Error Handling Pattern](#error-handling-pattern)
  - [Exit Codes](#exit-codes)
- [Pydantic v2 Models](#pydantic-v2-models)
  - [Model Definition](#model-definition)
  - [Validation & Usage](#validation-usage)
- [Testing Framework & Guidelines](#testing-framework-guidelines)
  - [Setup](#setup)
  - [Project Structure](#project-structure)
  - [Test Fixtures](#test-fixtures)
  - [Unit Tests](#unit-tests)
  - [CLI Command Tests](#cli-command-tests)
  - [GitHub API Mocking](#github-api-mocking)
  - [Coverage Targets](#coverage-targets)
  - [Manual Testing Checklist](#manual-testing-checklist)
- [CI/CD Configuration](#cicd-configuration)
  - [GitHub Actions](#github-actions)
  - [Pre-commit Hooks](#pre-commit-hooks)
- [Code Review Checklist](#code-review-checklist)
- [Best Practices Summary](#best-practices-summary)
  - [:check_mark: DO](#do)
  - [:cross_mark: DON'T](#dont)
- [References](#references)

## Python Code Standards

### PEP 8 Compliance

Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) with these specifics:

- **Line length**: 88 characters (Black default)
- **Indentation**: 4 spaces (never tabs)
- **Imports**: Organize with `isort` - stdlib, third-party, local
- **Blank lines**: 2 between top-level definitions, 1 between methods

**Linting & Formatting**:

```bash

## Code formatting (auto-fix)

pip install black
black src/cmrlab tests/

## Linting

pip install flake8
flake8 src/cmrlab tests/

## Import sorting

pip install isort
isort src/cmrlab tests/
```

### Type Hints (100% Required)

All public functions and classes must have complete type hints.

**Policy**:

- Use `from __future__ import annotations` for forward references
- Prefer `list[str]`, `dict[str, Any]` (PEP 585+) over `List`, `Dict`
- Annotate all parameters and return types
- Use `Annotated` for Typer parameters

**Example**:

```python
from typing import Optional, Any
from typing_extensions import Annotated
from pathlib import Path
from typer import Argument

def validate_repo(
    path: Annotated[Path, Argument(help="Repository path")],
    strict: Annotated[bool, Option("--strict")] = False,
) -> Optional[str]:
    """Validate repository structure.
    
    Args:
        path: Path to repository directory.
        strict: Enforce strict validation rules.
    
    Returns:
        Error message if invalid, None if valid.
    """
    ...
```

**Type Checking**:

```bash

## :inbox_tray: Install and run Pylance/Pyright

pip install pyright
pyright src/cmrlab

## Or mypy

pip install mypy
mypy src/cmrlab --strict
```

### :books: Docstrings (Google Style)

All public modules, classes, and functions require docstrings.

**Format**:

```python
def fetch_issues(owner: str, repo: str) -> list[IssueModel]:
    """Fetch issues from GitHub API.
    
    Retrieves all open and closed issues for a repository.
    Respects GitHub rate limits and authentication.
    
    Args:
        owner: GitHub organization or user name.
        repo: Repository name.
    
    Returns:
        List of IssueModel instances, sorted by number descending.
    
    Raises:
        ValueError: If CHIMERA_LAB_CLI_GITHUB_API token is not set.
        requests.HTTPError: If GitHub API returns error status.
    
    Example:
        >>> issues = fetch_issues("chimera-lab", "chimera-lab-cli.app")
        >>> print(f"Found {len(issues)} issues")
    """
    ...
```

**Module-level docstring**:

```python
"""Module for GitHub API operations.

This module provides the GitHubClient class for authenticated
API operations and helper functions for common tasks like
fetching and creating issues, labels, and milestones.

Environment Variables:
    CHIMERA_LAB_CLI_GITHUB_API: GitHub API authentication token.
"""
```

### Naming Conventions

| Entity | Style | Example | |--------|-------|---------| | Modules | `snake_case` | `repo.py`, `walker.py` | | Classes | `PascalCase` | `IssueModel`, `GitHubClient` | | Functions | `snake_case` | `get_repo_path()`, `fetch_issues()` | | Constants | `UPPER_SNAKE_CASE` | `MAX_RETRIES`, `CACHE_TTL` | | Private | Prefix `_` | `_internal_method()` | | Protected | Prefix `_` | `_helper_function()` |

**Command names**:

- Lowercase with hyphens: `docs-check`, `repo-issues`
- Action-first: `check`, `create`, `update`, `list`, `fix`

## Error Handling Standards

### Custom Exceptions

Define domain-specific exceptions in a central module:

```python

## src/cmrlab/errors.py

class ChimeraLabError(Exception):
    """Base exception for chimera-lab-cli."""
    pass

class RepositoryNotFoundError(ChimeraLabError):
    """Repository not found in organization."""
    pass

class ConfigurationError(ChimeraLabError):
    """Invalid configuration or missing required settings."""
    pass

class GitHubAPIError(ChimeraLabError):
    """GitHub API request failed."""
    pass
```

### Error Handling Pattern

```python
import typer
from rich.console import Console

console = Console()

try:
    result = operation()
except RepositoryNotFoundError as e:
    console.print(f"[bold red]Error:[/bold red] {e}")
    raise typer.Exit(1)
except ConfigurationError as e:
    console.print(f"[bold red]Configuration Error:[/bold red] {e}")
    console.print("[yellow]Hint:[/yellow] Check .chimera-lab/settings.json")
    raise typer.Exit(1)
except Exception as e:
    console.print(f"[bold red]Unexpected Error:[/bold red] {e}")
    raise typer.Exit(1)
```

### Exit Codes

- `0`: Success
- `1`: Command error (validation, missing file, etc.)
- `2`: Configuration error
- `126`: Permission denied
- `127`: Command not found

## Pydantic v2 Models

### Model Definition

```python
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional

class IssueModel(BaseModel):
    """GitHub issue representation."""
    
    model_config = ConfigDict(
        extra="ignore",  # Ignore unknown fields from API
        json_schema_extra={
            "example": {
                "number": 42,
                "title": "Add new feature",
                "state": "open",
            }
        }
    )
    
    number: int
    title: str
    state: str  # 'open' | 'closed'
    labels: list[str] = Field(default_factory=list)
    description: Optional[str] = None
```

### :rocket: Validation & Usage

```python

## Validate external data

try:
    issue = IssueModel.model_validate(api_response)
except ValidationError as e:
    console.print(f"[red]Invalid issue data: {e}[/red]")
    raise typer.Exit(1)

## Serialize for output

print(issue.model_dump_json(indent=2))

## Update model

updated = issue.model_copy(update={"state": "closed"})
```

## :test_tube: Testing Framework & Guidelines

### :gear: Setup

```bash

## :inbox_tray: Install testing dependencies

pip install pytest pytest-cov pytest-mock requests-mock

## :test_tube: Run tests

pytest -v

## With coverage

pytest --cov=src/cmrlab --cov-report=html
```

### :file_folder: Project Structure

```
tests/
├── conftest.py              # Shared fixtures
├── test_walker.py           # Unit tests for walker module
├── test_docs.py             # Unit tests for docs module
├── test_repo.py             # Unit tests for repo module
└── fixtures/
    ├── test_org/            # Mock organization
    └── test_repo/           # Mock repository
```

### Test Fixtures

**In `tests/conftest.py`**:

```python
import json
from pathlib import Path
import pytest

@pytest.fixture
def temp_repo(tmp_path: Path) -> Path:
    """Create a temporary repository with basic structure."""
    (tmp_path / ".chimera-lab").mkdir()
    (tmp_path / "README.md").write_text("# Test Repository\n")
    (tmp_path / ".chimera-lab" / "meta.json").write_text(
        json.dumps({"repo": "test.app", "org": "chimera-lab"})
    )
    return tmp_path

@pytest.fixture
def github_token(monkeypatch: pytest.MonkeyPatch) -> str:
    """Set GitHub API token in environment."""
    token = "ghp_test_token_1234567890"
    monkeypatch.setenv("CHIMERA_LAB_CLI_GITHUB_API", token)
    return token

@pytest.fixture
def mock_github_api(requests_mock):
    """Mock GitHub API endpoints."""
    base_url = "https://api.github.com"
    requests_mock.get(
        f"{base_url}/repos/test/repo/issues",
        json=[{"number": 1, "title": "Test", "state": "open"}]
    )
    return requests_mock
```

### :test_tube: Unit Tests

**Example: `tests/test_walker.py`**:

```python
import pytest
from pathlib import Path
from cmrlab.walker import Walker

class TestWalker:
    """Test Walker repository discovery."""
    
    def test_discover_repositories(self, temp_repo: Path):
        """Test repository discovery."""
        walker = Walker(temp_repo)
        repos = walker.discover_repositories()
        assert len(repos) > 0
    
    def test_invalid_path(self):
        """Test with non-existent path."""
        with pytest.raises(FileNotFoundError):
            Walker(Path("/nonexistent/path"))
    
    def test_get_org_path(self, monkeypatch: pytest.MonkeyPatch, temp_repo: Path):
        """Test organization path resolution."""
        monkeypatch.setenv("CHIMERA_LAB_CLI_ORG_PATH", str(temp_repo))
        path = Walker.get_org_path()
        assert path == temp_repo
```

### :test_tube: CLI Command Tests

**Using Typer's CliRunner**:

```python
from typer.testing import CliRunner
from cmrlab.main import app

runner = CliRunner()

class TestDocsCommand:
    """Test cmr docs check command."""
    
    def test_docs_check_success(self, temp_repo: Path):
        """Test successful documentation check."""
        result = runner.invoke(app, ["docs", "check", str(temp_repo)])
        assert result.exit_code in (0, 1)
        assert "Severity" in result.stdout
    
    def test_docs_check_strict_mode(self, temp_repo: Path):
        """Test strict mode validation."""
        result = runner.invoke(
            app,
            ["docs", "check", str(temp_repo), "--strict"]
        )
        # Should exit with error if warnings present
        assert result.exit_code in (0, 1)
    
    def test_missing_path(self):
        """Test with non-existent path."""
        result = runner.invoke(app, ["docs", "check", "/nonexistent"])
        assert result.exit_code != 0
        assert "not found" in result.stdout.lower()
```

### :electric_plug: GitHub API Mocking

```python
def test_fetch_issues(requests_mock, github_token):
    """Test GitHub issue fetching with mocked API."""
    requests_mock.get(
        "https://api.github.com/repos/owner/repo/issues",
        json=[
            {"number": 1, "title": "Issue 1", "state": "open"},
            {"number": 2, "title": "Issue 2", "state": "closed"},
        ]
    )
    
    from cmrlab.repo import fetch_issues
    issues = fetch_issues("owner", "repo")
    
    assert len(issues) == 2
    assert issues[0].number == 1
    assert issues[1].state == "closed"
```

### Coverage Targets

| Module | Target | Notes | |--------|--------|-------| | Core logic (walker, docs) | ≥85% | Critical functionality | | Commands | ≥70% | Integration tested via CLI runner | | Types | ≥90% | Pydantic models should validate data | | Utilities | ≥75% | Helper functions |

**Coverage report**:

```bash
pytest --cov=src/cmrlab --cov-report=term-missing
```

### :test_tube: Manual Testing Checklist

For each command before committing:

- [ ] `cmr <group> --help` displays accurate help text
- [ ] Required arguments are validated and show clear errors
- [ ] Optional arguments work with defaults
- [ ] Error messages are actionable and color-coded
- [ ] Output is properly formatted (Rich tables, JSON, etc.)
- [ ] Works with and without environment variables
- [ ] Handles missing files and invalid paths gracefully
- [ ] Exit codes are correct (0 for success, 1 for errors)

**Test scenario**:

```bash

## :sos: Help text

cmr docs --help

## Success case

cmr docs check

## Error case

cmr docs check /nonexistent
```

## :wrench: CI/CD Configuration

### GitHub Actions

**File: `.github/workflows/test.yml`**:

```yaml
name: Test

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.8", "3.9", "3.10", "3.11"]
    
    steps:

      - uses: actions/checkout@v3
      
      - name: Set up Python

        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}
          cache: 'pip'
      
      - name: Install dependencies

        run: |
          pip install -e .
          pip install pytest pytest-cov black flake8 mypy
      
      - name: Lint with Black

        run: black --check src/cmrlab tests/
      
      - name: Lint with Flake8

        run: flake8 src/cmrlab tests/
      
      - name: Type check with Mypy

        run: mypy src/cmrlab --strict
      
      - name: Run tests

        run: pytest --cov=src/cmrlab --cov-report=xml
      
      - name: Upload coverage

        uses: codecov/codecov-action@v3
```

### Pre-commit Hooks

**File: `.pre-commit-config.yaml`**:

```yaml
repos:

  - repo: https://github.com/psf/black

    rev: 23.1.0
    hooks:

      - id: black

        language_version: python3.11
  
  - repo: https://github.com/PyCQA/flake8

    rev: 6.0.0
    hooks:

      - id: flake8

        args: [--max-line-length=88]
  
  - repo: https://github.com/PyCQA/isort

    rev: 5.12.0
    hooks:

      - id: isort

        args: [--profile=black]

  - repo: https://github.com/pre-commit/mirrors-mypy

    rev: v1.0.0
    hooks:

      - id: mypy

        additional_dependencies: [types-requests]
```

**Setup**:

```bash
pip install pre-commit
pre-commit install
pre-commit run --all-files  # Manual run
```

## Code Review Checklist

Before submitting pull request:

- [ ] **Type Hints**: 100% coverage on public APIs
- [ ] **Docstrings**: All public functions/classes documented
- [ ] **Error Handling**: Custom exceptions used, clear messages
- [ ] **Rich Output**: No plain `print()`, use Rich formatting
- [ ] **Pydantic**: Models validate external data
- [ ] **Walker**: Used for path discovery, no hardcoded paths
- [ ] **Tests**: Unit tests for core logic, CLI tests for commands
- [ ] **Coverage**: Meets module targets (70-85%)
- [ ] **Linting**: Black, Flake8, Mypy pass
- [ ] **Manual Testing**: Checklist completed
- [ ] **Documentation**: Knowledge base updated
- [ ] **Commit**: Message follows convention (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`)
- [ ] **Markdown**: Follows markdown standards (see below)

## :page_facing_up: Markdown Standards

### Ordered List Numbering

**Rule**: All ordered lists must use sequential numbering (1, 2, 3...) or lazy numbering (1, 1, 1...).

**Valid Examples**:

```markdown
## Sequential numbering (preferred)
1. First item
2. Second item
3. Third item

## Lazy numbering (allowed)
1. First item
1. Second item
1. Third item
```

**Invalid Examples**:

```markdown
## ❌ Non-sequential
1. First item
3. Second item (should be 2)
2. Third item (should be 3)

## ❌ Not starting at 1
2. First item (should be 1)
3. Second item (should be 2)
```

**Auto-fix**: `cmr docs fix` automatically renumbers lists to sequential format.

**Validator**: `OrderedListValidator` (in `src/cmrlab/validators/ordered_lists.py`)

**Configuration**:

```python
# In ValidationRules
ordered_lists:
  enabled: true
  enforce_sequential: false  # Allow both sequential and lazy
  auto_fix_enabled: true
```

### Code Block Language Specification

**Rule**: All code blocks must specify a language identifier.

**Valid Examples**:

```markdown
## Python code
```python
def hello():
    print("world")
```

## Shell script
```bash
echo "hello"
ls -la
```

## JSON data
```json
{
  "key": "value"
}
```
```

**Invalid Example**:

```markdown
## ❌ Missing language
```
print("hello")
```
```

**Auto-fix**: `cmr docs fix` attempts to detect language using `pygments` and adds it automatically when confident.

**Validator**: `CodeBlockFormatValidator` (in `src/cmrlab/validators/code_block_format.py`)

**Configuration**:

```python
# In ValidationRules
code_block_format:
  enabled: true
  require_language: true
  detect_language: true  # Use pygments for detection
  auto_fix_enabled: true
```

**Detection Examples**:

- Detects Python from syntax patterns (def, class, import)
- Detects JavaScript from syntax (function, const, let)
- Detects JSON from structure ({}, [])
- Detects Bash from commands (echo, cd, ls)

**Note**: Detection is conservative - only adds language when confidence is high. Ambiguous cases are reported but not auto-fixed.

## Best Practices Summary

### :check_mark: DO

- Use type hints on all public APIs
- Write comprehensive docstrings
- Handle errors with custom exceptions
- Use Rich for all output formatting
- Validate data with Pydantic models
- Use Walker for path discovery
- Test with pytest and CLI runner
- Document in knowledge base
- Use environment variables for config
- Cache expensive operations

### :cross_mark: DON'T

- Skip type hints or use `Any` carelessly
- Use plain `print()` for output
- Catch broad exceptions (`except Exception:`)
- Hardcode paths or credentials
- Trust external data without validation
- Use global mutable state
- Ignore test coverage
- Commit without testing
- Force push to main branch
- Deploy without CI/CD passing

## :books: References

- [Python PEP 8](https://www.python.org/dev/peps/pep-0008/)
- [Google Style Guide - Python](https://google.github.io/styleguide/pyguide.html)
- [Pydantic v2 Docs](https://docs.pydantic.dev/latest/)
- [Pytest Docs](https://docs.pytest.org/)
- [Rich Documentation](https://rich.readthedocs.io/)
- [Typer Documentation](https://typer.tiangolo.com/)
