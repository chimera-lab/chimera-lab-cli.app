# :hammer_and_wrench: Development Workflow

## :book: Table of Contents

- [:hammer\_and\_wrench: Development Workflow](#hammer_and_wrench-development-workflow)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Prerequisites](#clipboard-prerequisites)
  - [:gear: Initial Setup](#gear-initial-setup)
    - [1. Clone Repository with Submodules](#1-clone-repository-with-submodules)
    - [2. Create Virtual Environment](#2-create-virtual-environment)
    - [:inbox\_tray: 3. Install in Editable Mode](#inbox_tray-3-install-in-editable-mode)
    - [:inbox\_tray: 4. Install Development Dependencies (Optional)](#inbox_tray-4-install-development-dependencies-optional)
  - [:file\_folder: Project Structure](#file_folder-project-structure)
  - [:hammer\_and\_wrench: Development Workflow](#hammer_and_wrench-development-workflow)
    - [1. Create Feature Branch](#1-create-feature-branch)
    - [2. Implement Changes](#2-implement-changes)
      - [Adding a New Command](#adding-a-new-command)
      - [Adding a New Type](#adding-a-new-type)
    - [:pushpin: 3. Update Version](#pushpin-3-update-version)
    - [4. Test Changes](#4-test-changes)
    - [5. Commit Changes](#5-commit-changes)
  - [Code Conventions](#code-conventions)
    - [Naming](#naming)
    - [Type Hints](#type-hints)
    - [:books: Documentation](#books-documentation)
    - [Error Handling](#error-handling)
    - [Command Decorators](#command-decorators)
  - [Debugging](#debugging)
    - [Enable Verbose Output](#enable-verbose-output)
    - [Python Debugger](#python-debugger)
    - [Rich Inspect](#rich-inspect)
  - [:test\_tube: Testing](#test_tube-testing)
    - [:test\_tube: Manual Testing](#test_tube-manual-testing)
    - [:test\_tube: Unit Testing (Future)](#test_tube-unit-testing-future)
  - [:test\_tube: Testing Framework and Guidelines](#test_tube-testing-framework-and-guidelines)
    - [:gear: Pytest Setup](#gear-pytest-setup)
    - [Test Layout and Fixtures](#test-layout-and-fixtures)
    - [:test\_tube: CLI Command Testing (Typer)](#test_tube-cli-command-testing-typer)
    - [:test\_tube: Golden Output Tests (Rich)](#test_tube-golden-output-tests-rich)
    - [Coverage Targets](#coverage-targets)
    - [Requests Mocking](#requests-mocking)
    - [:test\_tube: Manual Testing Checklist](#test_tube-manual-testing-checklist)
    - [CI Suggestions (Optional)](#ci-suggestions-optional)
  - [:tada: Release Process](#tada-release-process)
    - [:pushpin: 1. Update Version](#pushpin-1-update-version)
    - [:books: 2. Update Documentation](#books-2-update-documentation)
    - [3. Create Git Tag](#3-create-git-tag)
    - [4. Build Distribution](#4-build-distribution)
    - [5. Publish to PyPI (Future)](#5-publish-to-pypi-future)
  - [:mag: Troubleshooting](#mag-troubleshooting)
    - [Import Errors](#import-errors)
    - [Command Not Found](#command-not-found)
    - [:warning: Virtual Environment Issues](#warning-virtual-environment-issues)
    - [:warning: Type Checking Issues](#warning-type-checking-issues)
  - [:busts\_in\_silhouette: Contributing Guidelines](#busts_in_silhouette-contributing-guidelines)
  - [:books: Resources](#books-resources)

## :book: Table of content

- [Table of content](#table-of-content)
- [:hammer_and_wrench: Development Workflow](#hammerandwrench-development-workflow)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Prerequisites](#clipboard-prerequisites)
  - [:gear: Initial Setup](#gear-initial-setup)
    - [1. Clone Repository with Submodules](#1-clone-repository-with-submodules)
    - [2. Create Virtual Environment](#2-create-virtual-environment)
    - [:inbox_tray: 3. Install in Editable Mode](#inboxtray-3-install-in-editable-mode)
    - [:inbox_tray: 4. Install Development Dependencies (Optional)](#inboxtray-4-install-development-dependencies-optional)
  - [:file_folder: Project Structure](#filefolder-project-structure)
  - [:hammer_and_wrench: Development Workflow](#hammerandwrench-development-workflow)
    - [1. Create Feature Branch](#1-create-feature-branch)
    - [2. Implement Changes](#2-implement-changes)
      - [Adding a New Command](#adding-a-new-command)
      - [Adding a New Type](#adding-a-new-type)
    - [:pushpin: 3. Update Version](#pushpin-3-update-version)
    - [4. Test Changes](#4-test-changes)
    - [5. Commit Changes](#5-commit-changes)
  - [Code Conventions](#code-conventions)
    - [Naming](#naming)
    - [Type Hints](#type-hints)
    - [:books: Documentation](#books-documentation)
    - [Error Handling](#error-handling)
    - [Command Decorators](#command-decorators)
  - [Debugging](#debugging)
    - [Enable Verbose Output](#enable-verbose-output)
    - [Python Debugger](#python-debugger)
    - [Rich Inspect](#rich-inspect)
  - [:test_tube: Testing](#testtube-testing)
    - [:test_tube: Manual Testing](#testtube-manual-testing)
    - [:test_tube: Unit Testing (Future)](#testtube-unit-testing-future)
  - [:test_tube: Testing Framework and Guidelines](#testtube-testing-framework-and-guidelines)
    - [:gear: Pytest Setup](#gear-pytest-setup)
    - [Test Layout and Fixtures](#test-layout-and-fixtures)
    - [:test_tube: CLI Command Testing (Typer)](#testtube-cli-command-testing-typer)
    - [:test_tube: Golden Output Tests (Rich)](#testtube-golden-output-tests-rich)
    - [Coverage Targets](#coverage-targets)
    - [Requests Mocking](#requests-mocking)
    - [:test_tube: Manual Testing Checklist](#testtube-manual-testing-checklist)
    - [CI Suggestions (Optional)](#ci-suggestions-optional)
  - [:tada: Release Process](#tada-release-process)
    - [:pushpin: 1. Update Version](#pushpin-1-update-version)
    - [:books: 2. Update Documentation](#books-2-update-documentation)
    - [3. Create Git Tag](#3-create-git-tag)
    - [4. Build Distribution](#4-build-distribution)
    - [5. Publish to PyPI (Future)](#5-publish-to-pypi-future)
  - [:mag: Troubleshooting](#mag-troubleshooting)
    - [Import Errors](#import-errors)
    - [Command Not Found](#command-not-found)
    - [:warning: Virtual Environment Issues](#warning-virtual-environment-issues)
    - [:warning: Type Checking Issues](#warning-type-checking-issues)
  - [:busts_in_silhouette: Contributing Guidelines](#bustsinsilhouette-contributing-guidelines)
  - [:books: Resources](#books-resources)

## :book: Table of content

- [Table of content](#table-of-content)
- [Prerequisites](#prerequisites)
- [Initial Setup](#initial-setup)
  - [1. Clone Repository with Submodules](#1-clone-repository-with-submodules)
  - [2. Create Virtual Environment](#2-create-virtual-environment)
  - [3. Install in Editable Mode](#3-install-in-editable-mode)
  - [4. Install Development Dependencies (Optional)](#4-install-development-dependencies-optional)
- [Project Structure](#project-structure)
- [Development Workflow](#development-workflow)
  - [1. Create Feature Branch](#1-create-feature-branch)
  - [2. Implement Changes](#2-implement-changes)
    - [Adding a New Command](#adding-a-new-command)
    - [Adding a New Type](#adding-a-new-type)
  - [3. Update Version](#3-update-version)
  - [4. Test Changes](#4-test-changes)
  - [5. Commit Changes](#5-commit-changes)
- [Code Conventions](#code-conventions)
  - [Naming](#naming)
  - [Type Hints](#type-hints)
  - [Documentation](#documentation)
  - [Error Handling](#error-handling)
  - [Command Decorators](#command-decorators)
- [Debugging](#debugging)
  - [Enable Verbose Output](#enable-verbose-output)
  - [Python Debugger](#python-debugger)
  - [Rich Inspect](#rich-inspect)
- [Testing](#testing)
  - [Manual Testing](#manual-testing)
  - [Unit Testing (Future)](#unit-testing-future)
- [Testing Framework and Guidelines](#testing-framework-and-guidelines)
  - [Pytest Setup](#pytest-setup)
  - [Test Layout and Fixtures](#test-layout-and-fixtures)
  - [CLI Command Testing (Typer)](#cli-command-testing-typer)
  - [Golden Output Tests (Rich)](#golden-output-tests-rich)
  - [Coverage Targets](#coverage-targets)
  - [Requests Mocking](#requests-mocking)
  - [Manual Testing Checklist](#manual-testing-checklist)
  - [CI Suggestions (Optional)](#ci-suggestions-optional)
- [Release Process](#release-process)
  - [1. Update Version](#1-update-version)
  - [2. Update Documentation](#2-update-documentation)
  - [3. Create Git Tag](#3-create-git-tag)
  - [4. Build Distribution](#4-build-distribution)
  - [5. Publish to PyPI (Future)](#5-publish-to-pypi-future)
- [Troubleshooting](#troubleshooting)
  - [Import Errors](#import-errors)
  - [Command Not Found](#command-not-found)
  - [Virtual Environment Issues](#virtual-environment-issues)
  - [Type Checking Issues](#type-checking-issues)
- [Contributing Guidelines](#contributing-guidelines)
- [Resources](#resources)

## :clipboard: Prerequisites

- **Python** 3.8 or higher
- **Git** 2.x
- **GitHub CLI** (`gh`) - for GitHub integration
- **Virtual environment** tool (venv, virtualenv, or conda)

## :gear: Initial Setup

### 1. Clone Repository with Submodules

**Important**: Clone with `--recurse-submodules` to get the test repository:

```bash

## Clone the repository with submodules

git clone --recurse-submodules https://github.com/chimera-lab/chimera-lab-cli.app.git
cd chimera-lab-cli.app

## If already cloned without submodules, initialize them:

git submodule update --init --recursive
```

**About test.repository submodule**:

- This is a **real chimera-lab repository** used for testing CLI functionality
- Contains `.chimera-lab/` metadata, docs, and proper repository structure
- NOT a directory for test scripts - it's a test subject for the CLI
- Used to validate commands like `cmr docs check`, `cmr repo sync`, `cmr repo setup`

### 2. Create Virtual Environment

```bash

## Using Python venv

python3 -m venv .venv

## Activate virtual environment

## Linux/macOS:

source .venv/bin/activate

## Windows:

.venv\Scripts\activate
```

### :inbox_tray: 3. Install in Editable Mode

```bash

## :inbox_tray: Install package with dependencies

pip install -e .

## :inbox_tray: Verify installation

cmr --help
```

This installs the package in "editable" mode, meaning changes to source code are immediately reflected without reinstalling.

### :inbox_tray: 4. Install Development Dependencies (Optional)

```bash

## Add to pyproject.toml:

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-cov>=4.0",
    "black>=23.0",
    "flake8>=6.0",
    "mypy>=1.0"
]

## :inbox_tray: Install dev dependencies

pip install -e ".[dev]"
```

## :file_folder: Project Structure

```
chimera-lab-cli.app/
├── src/cmrlab/              # Main source code
│   ├── __init__.py          # Version: __version__ = "0.0.1"
│   ├── main.py              # Entry point
│   ├── app.py               # ChimeraLab Typer app
│   ├── cwd.py               # cwd commands
│   ├── repo.py              # repo commands
│   ├── docs.py              # docs commands
│   ├── graph.py             # graph commands
│   ├── rules.py             # rules commands
│   ├── template.py          # template commands
│   ├── walker.py            # Path navigation utility
│   └── types/               # Pydantic models
│       ├── __init__.py
│       ├── issues.py
│       ├── labels.py
│       ├── milestones.py
│       └── repository.py
├── pyproject.toml           # Package configuration
├── .github/                 # GitHub metadata
│   ├── README.md            # Main documentation
│   ├── agents/              # AI agent definitions
│   ├── prompts/             # Prompt templates
│   ├── knowledge/           # Knowledge base
│   └── docs/                # Technical docs (this file)
└── test.repository/         # Submodule: chimera-lab test repository (NOT test scripts)
    ├── .chimera-lab/        # Contains metadata for testing
    ├── docs/                # Sample documentation for validation tests
    └── [various files]      # Real chimera-lab structure for CLI testing
```

## :hammer_and_wrench: Development Workflow

### 1. Create Feature Branch

```bash
git checkout -b feature/new-command
```

### 2. Implement Changes

#### Adding a New Command

1. **Create or modify command group module** (e.g., `src/cmrlab/newfeature.py`):

```python
from typer import Typer
from typing import Any

class NewFeature(Typer):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def default():  # type: ignore
            """Description of command group"""

        @self.command()
        def subcommand() -> None:  # type: ignore
            """Description of subcommand"""
            print("Implementation")

newfeature = NewFeature(
    name="newfeature",
    invoke_without_command=True,
    no_args_is_help=True,
)
```

1. **Register in `app.py`**:

```python
from cmrlab.newfeature import newfeature

class ChimeraLab(Typer):
    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.add_typer(cwd)
        self.add_typer(repo)
        self.add_typer(newfeature)  # Add new command group
```

1. **Test the command**:

```bash
cmr newfeature --help
cmr newfeature subcommand
```

#### Adding a New Type

1. **Create Pydantic model** in `src/cmrlab/types/`:

```python
from pydantic import BaseModel
from typing import Optional, List

class NewModel(BaseModel):
    """Model description"""
    field1: str
    field2: Optional[int] = None

    class Config:
        extra = "forbid"  # Strict validation

class NewCollection(BaseModel):
    items: List[NewModel] = []
```

1. **Use in command**:

```python
from cmrlab.types.newtype import NewModel, NewCollection
from json import loads
from pathlib import Path

data = loads(Path(".chimera-lab/data.json").read_text())
collection = NewCollection(items=data)
```

### :pushpin: 3. Update Version

Edit `src/cmrlab/__init__.py`:

```python
__version__ = "0.0.2"  # Increment version
```

### 4. Test Changes

```bash

## :test_tube: Manual testing

cmr newfeature subcommand

## :wrench: Unit tests (if configured)

pytest

## :wrench: Type checking (if mypy configured)

mypy src/cmrlab

## :wrench: Code formatting (if black configured)

black src/cmrlab
```

### 5. Commit Changes

```bash

## Stage changes

git add src/cmrlab/

## Commit with descriptive message

git commit -m "feat: add newfeature command for X functionality"

## Push to remote

git push origin feature/new-command
```

## Code Conventions

### Naming

- **Modules**: lowercase with underscores (`repo.py`, `walker.py`)
- **Classes**: PascalCase (`ChimeraLab`, `IssueModel`)
- **Functions**: lowercase with underscores (`get_repo_path()`)
- **Constants**: UPPERCASE (`CHIMERA_LAB_CLI_ORG_PATH`)

### Type Hints

Always use type hints for function signatures:

```python
from typing import List, Optional
from pathlib import Path

def process_repo(path: Path, level: int = 1) -> Optional[str]:
    """Process repository at given path"""
    pass
```

### :books: Documentation

Use docstrings for all public functions and classes:

```python
def get_repos(level: int = 1) -> List[RepoModel]:
    """Recursively iterate repositories.
    
    Args:
        level: Starting level for iteration
        
    Returns:
        List of RepoModel instances with metadata
    """
    pass
```

### Error Handling

Use Rich for user-facing errors:

```python
from rich.console import Console

console = Console(stderr=True)

if not path.exists():
    console.print(f"[red]Path not found: {path}[/red]")
    exit(1)
```

### Command Decorators

Use type comments to suppress type checker warnings:

```python
@self.command()
def mycommand() -> None:  # type: ignore[reportUnusedFunction]
    """Command implementation"""
    pass
```

## Debugging

### Enable Verbose Output

```python
from rich import print

## Debug information

print(f"[yellow]Debug: repo_path={repo_path}[/yellow]")
```

### Python Debugger

```python
import pdb; pdb.set_trace()  # Breakpoint
```

### Rich Inspect

```python
from rich import inspect

inspect(some_object)  # Pretty-print object details
```

## :test_tube: Testing

### :test_tube: Manual Testing

1. Create test organization structure:

```bash
mkdir -p test-org/.chimera-lab
echo '{"items": []}' > test-org/.chimera-lab/issues.json
```

1. Set environment variable:

```bash
export CHIMERA_LAB_CLI_ORG_PATH=/path/to/test-org
```

1. Test commands:

```bash
cmr cwd org
cmr repo issues
```

### :test_tube: Unit Testing (Future)

```python

## :test_tube: tests/test_walker.py

from cmrlab.walker import Walker

def test_get_org_path(tmp_path):
    # Create test structure
    org_dir = tmp_path / ".chimera-lab"
    org_dir.mkdir()

    # Test
    assert str(tmp_path) == Walker.get_org_path()
```

## :test_tube: Testing Framework and Guidelines

### :gear: Pytest Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install pytest requests-mock coverage
```

Run tests:

```bash
pytest -q
```

### Test Layout and Fixtures

- Structure:
  - `tests/` root
  - `tests/conftest.py` for shared fixtures
  - `tests/<module>/test_<feature>.py` for module-specific tests

Example fixture (in `tests/conftest.py`):

```python
import json
from pathlib import Path
import pytest

@pytest.fixture
def temp_repo(tmp_path: Path) -> Path:
    (tmp_path / ".chimera-lab").mkdir()
    (tmp_path / "README.md").write_text("# :loudspeaker: Test\n", encoding="utf-8")
    (tmp_path / ".chimera-lab" / "meta.json").write_text(json.dumps({"repo": "x", "org": "y"}), encoding="utf-8")
    return tmp_path
```

### :test_tube: CLI Command Testing (Typer)

Use Typer’s `CliRunner` to invoke commands deterministically:

```python
from typer.testing import CliRunner
from cmrlab.main import main

runner = CliRunner()

def test_docs_check_runs(temp_repo):
    result = runner.invoke(main, ["docs", "check", str(temp_repo)])
    assert result.exit_code in (0, 1)
    assert "Severity" in result.stdout
```

### :test_tube: Golden Output Tests (Rich)

Capture output and compare to a baseline string/file for stable table formatting. Keep baselines small and update cautiously.

### Coverage Targets

Aim for ≥80% line coverage on core modules (`walker.py`, `docs.py`, `repo.py`, `types/*`).

Commands:

```bash
coverage run -m pytest
coverage report -m
```

### Requests Mocking

Use `requests-mock` for GitHub client tests; never hit live APIs in unit tests.

```python
def test_github_client_issues(requests_mock):
    requests_mock.get("https://api.github.com/repos/o/r/issues", json=[{"number": 1, "title": "x"}])
    # exercise client and assert
```

### :test_tube: Manual Testing Checklist

- `cmr <group> --help` shows accurate help.
- `cmr docs check` exits with 1 when errors or `--strict` warnings present.
- External link validation runs only with `--check-external`; respects timeouts.
- Outputs are readable tables with relative paths.

### CI Suggestions (Optional)

- GitHub Actions: set up Python, install deps, run tests and coverage, archive coverage report.
- Cache `.venv` and pip wheels; pin Python version per project.

## :tada: Release Process

### :pushpin: 1. Update Version

```python

## src/cmrlab/__init__.py

__version__ = "1.0.0"
```

### :books: 2. Update Documentation

- Update `.github/README.md` with new features
- Update knowledge base if needed
- Update this document if workflow changed

### 3. Create Git Tag

```bash
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0
```

### 4. Build Distribution

```bash
pip install build
python -m build
```

### 5. Publish to PyPI (Future)

```bash
pip install twine
twine upload dist/*
```

## :mag: Troubleshooting

### Import Errors

```bash

## :inbox_tray: Reinstall in editable mode

pip install -e .
```

### Command Not Found

```bash

## :inbox_tray: Check installation

which cmr

## :inbox_tray: Reinstall

pip uninstall chimera-lab-cli
pip install -e .
```

### :warning: Virtual Environment Issues

```bash

## Deactivate and reactivate

deactivate
source .venv/bin/activate
```

### :warning: Type Checking Issues

```bash

## :inbox_tray: Install type stubs

pip install types-requests
```

## :busts_in_silhouette: Contributing Guidelines

1. **Fork** the repository
1. **Create feature branch** from `main`
1. **Implement changes** with tests
1. **Update documentation**
1. **Submit pull request** with clear description
1. **Address review feedback**

## :books: Resources

- [Typer Documentation](https://typer.tiangolo.com/)
- [Rich Documentation](https://rich.readthedocs.io/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [GitPython Documentation](https://gitpython.readthedocs.io/)
