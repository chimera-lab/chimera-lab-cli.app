# File Filtering System

## :book: Table of Contents

- [File Filtering System](#file-filtering-system)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Overview](#clipboard-overview)
  - [:sparkles: Features](#sparkles-features)
    - [1. Repository Boundary Checking](#1-repository-boundary-checking)
    - [2. Git Submodule Exclusion](#2-git-submodule-exclusion)
    - [3. .gitignore Compliance](#3-gitignore-compliance)
    - [:file\_folder: 4. Standard Directory Exclusion](#file_folder-4-standard-directory-exclusion)
    - [5. Custom File Filtering](#5-custom-file-filtering)
  - [:electric\_plug: API Reference](#electric_plug-api-reference)
    - [Primary Functions](#primary-functions)
      - [`get\_repo\_files(repo\_path, file\_filter=None, exclude\_patterns=None, use\_gitignore=True)`](#get_repo_filesrepo_path-file_filternone-exclude_patternsnone-use_gitignoretrue)
      - [`get\_markdown\_files(repo\_path, exclude\_patterns=None, use\_gitignore=True)`](#get_markdown_filesrepo_path-exclude_patternsnone-use_gitignoretrue)
      - [`get\_json\_files(repo\_path, exclude\_patterns=None, use\_gitignore=True)`](#get_json_filesrepo_path-exclude_patternsnone-use_gitignoretrue)
      - [`get\_python\_files(repo\_path, exclude\_patterns=None, use\_gitignore=True)`](#get_python_filesrepo_path-exclude_patternsnone-use_gitignoretrue)
    - [:sos: Helper Functions](#sos-helper-functions)
      - [`is\_path\_in\_repo(file\_path, repo\_path) -> bool`](#is_path_in_repofile_path-repo_path---bool)
      - [`is\_excluded\_by\_pattern(file\_path, exclude\_patterns) -> bool`](#is_excluded_by_patternfile_path-exclude_patterns---bool)
      - [`is\_excluded\_by\_gitignore(file\_path, repo\_path) -> bool`](#is_excluded_by_gitignorefile_path-repo_path---bool)
  - [Integration in Commands](#integration-in-commands)
    - [:books: `cmr docs check` / `cmr docs fix`](#books-cmr-docs-check-cmr-docs-fix)
    - [`cmr repo init`](#cmr-repo-init)
  - [Filtering Layers (Applied in Order)](#filtering-layers-applied-in-order)
  - [:bulb: Examples](#bulb-examples)
    - [Example 1: Find all markdown files](#example-1-find-all-markdown-files)
    - [Example 2: Find files with custom filter](#example-2-find-files-with-custom-filter)
    - [Example 3: Exclude additional patterns](#example-3-exclude-additional-patterns)
    - [Example 4: Disable .gitignore checking](#example-4-disable-gitignore-checking)
  - [:zap: Performance Considerations](#zap-performance-considerations)
    - [Optimization: git check-ignore](#optimization-git-check-ignore)
    - [Optimization: Lazy Evaluation](#optimization-lazy-evaluation)
    - [Optimization: Caching](#optimization-caching)
  - [:test\_tube: Testing](#test_tube-testing)
  - [Backward Compatibility](#backward-compatibility)
  - [Future Enhancements](#future-enhancements)
  - [:books: References](#books-references)

## :book: Table of content

- [Table of content](#table-of-content)
- [File Filtering System](#file-filtering-system)
  - [:clipboard: Overview](#clipboard-overview)
  - [:sparkles: Features](#sparkles-features)
    - [1. Repository Boundary Checking](#1-repository-boundary-checking)
    - [2. Git Submodule Exclusion](#2-git-submodule-exclusion)
    - [3. .gitignore Compliance](#3-gitignore-compliance)
    - [:file_folder: 4. Standard Directory Exclusion](#filefolder-4-standard-directory-exclusion)
    - [5. Custom File Filtering](#5-custom-file-filtering)
  - [:electric_plug: API Reference](#electricplug-api-reference)
    - [Primary Functions](#primary-functions)
      - [`get_repo_files(repo_path, file_filter=None, exclude_patterns=None, use_gitignore=True)`](#getrepofilesrepopath-filefilternone-excludepatternsnone-usegitignoretrue)
      - [`get_markdown_files(repo_path, exclude_patterns=None, use_gitignore=True)`](#getmarkdownfilesrepopath-excludepatternsnone-usegitignoretrue)
      - [`get_json_files(repo_path, exclude_patterns=None, use_gitignore=True)`](#getjsonfilesrepopath-excludepatternsnone-usegitignoretrue)
      - [`get_python_files(repo_path, exclude_patterns=None, use_gitignore=True)`](#getpythonfilesrepopath-excludepatternsnone-usegitignoretrue)
    - [:sos: Helper Functions](#sos-helper-functions)
      - [`is_path_in_repo(file_path, repo_path) -> bool`](#ispathinrepofilepath-repopath---bool)
      - [`is_excluded_by_pattern(file_path, exclude_patterns) -> bool`](#isexcludedbypatternfilepath-excludepatterns---bool)
      - [`is_excluded_by_gitignore(file_path, repo_path) -> bool`](#isexcludedbygitignorefilepath-repopath---bool)
  - [Integration in Commands](#integration-in-commands)
    - [:books: `cmr docs check` / `cmr docs fix`](#books-cmr-docs-check-cmr-docs-fix)
    - [`cmr repo init`](#cmr-repo-init)
  - [Filtering Layers (Applied in Order)](#filtering-layers-applied-in-order)
  - [:bulb: Examples](#bulb-examples)
    - [Example 1: Find all markdown files](#example-1-find-all-markdown-files)
    - [Example 2: Find files with custom filter](#example-2-find-files-with-custom-filter)
    - [Example 3: Exclude additional patterns](#example-3-exclude-additional-patterns)
    - [Example 4: Disable .gitignore checking](#example-4-disable-gitignore-checking)
  - [:zap: Performance Considerations](#zap-performance-considerations)
    - [Optimization: git check-ignore](#optimization-git-check-ignore)
    - [Optimization: Lazy Evaluation](#optimization-lazy-evaluation)
    - [Optimization: Caching](#optimization-caching)
  - [:test_tube: Testing](#testtube-testing)
  - [Backward Compatibility](#backward-compatibility)
  - [Future Enhancements](#future-enhancements)
  - [:books: References](#books-references)

## :clipboard: Overview

A reusable file filtering system has been implemented to ensure that `cmr repo` and `cmr docs` commands only operate on files within the repository while respecting `.gitignore` rules.

**Location**: `src/cmrlab/file_filter.py`

## :sparkles: Features

### 1. Repository Boundary Checking

Files are validated to ensure they are within the repository's root directory. Files outside the repo are automatically excluded.

### 2. Git Submodule Exclusion

Files within git submodules are automatically detected and excluded. The system reads `.gitmodules` to identify submodule paths and ensures no operations are performed on external repositories.

### 3. .gitignore Compliance

The system respects `.gitignore` rules using `git check-ignore`, which properly interprets gitignore syntax including:

- Negation patterns (`!file`)
- Wildcard patterns (`*.log`)
- Directory patterns (`node_modules/`)
- Path patterns (`src/*.py`)

### :file_folder: 4. Standard Directory Exclusion

The following directories/patterns are always excluded:

- `.git` - Git internals
- `.github` - GitHub workflows and configuration (special cases handled separately)
- `.template` - Template submodules
- `egg-info` - Python package metadata
- `.venv` - Virtual environments
- `node_modules` - Node dependencies
- `.pytest_cache` - Pytest cache
- `__pycache__` - Python cache
- `.coverage` - Coverage reports
- `dist`, `build` - Build artifacts
- `.idea`, `.vscode` - IDE configs

### 5. Custom File Filtering

Supports optional custom filter functions for file type selection:

```python
from pathlib import Path
from cmrlab.file_filter import get_repo_files

## :file_folder: Get Python files in src directory
py_files = get_repo_files(
    Path('/repo'),
    file_filter=lambda p: p.suffix == '.py' and 'src' in p.parts
)
```

## :electric_plug: API Reference

### Primary Functions

#### `get_repo_files(repo_path, file_filter=None, exclude_patterns=None, use_gitignore=True)`

Get list of files in repository, applying all filters.

**Parameters:**

- `repo_path` (Path): Repository root directory
- `file_filter` (Callable, optional): Custom filter function
- `exclude_patterns` (Set[str], optional): Additional patterns to exclude
- `use_gitignore` (bool): Whether to respect .gitignore (default: True)

**Returns:** List[Path] - Filtered file paths

**Example:**

```python
from pathlib import Path
from cmrlab.file_filter import get_repo_files

files = get_repo_files(Path('/repo'))
for file in files:
    process(file)
```

#### `get_markdown_files(repo_path, exclude_patterns=None, use_gitignore=True)`

Get all markdown files in repository.

**Example:**

```python
md_files = get_markdown_files(Path('/repo'))
## Returns all .md files, excluding .github, .git, etc.
```

#### `get_json_files(repo_path, exclude_patterns=None, use_gitignore=True)`

Get all JSON files in repository.

#### `get_python_files(repo_path, exclude_patterns=None, use_gitignore=True)`

Get all Python files in repository.

### :sos: Helper Functions

#### `is_path_in_repo(file_path, repo_path) -> bool`

Check if a file is within repository boundaries.

#### `is_excluded_by_pattern(file_path, exclude_patterns) -> bool`

Check if file matches any exclude pattern.

#### `is_excluded_by_gitignore(file_path, repo_path) -> bool`

Check if file is ignored by .gitignore using `git check-ignore`.

## Integration in Commands

### :books: `cmr docs check` / `cmr docs fix`

Uses `get_markdown_files()` to discover files for validation/fixing.

**File scope:** All markdown files in repo, excluding:

- Submodule files (external repositories)
- `.github/` (special handling via `_check_template_files()`)
- `.git/`
- `.template/` (unless part of main repo structure)
- Ignored files in .gitignore

### `cmr repo init`

Uses `get_markdown_files()` for validating repository structure.

**File scope:** Template structure validation uses the same filters, excluding submodules.

## Filtering Layers (Applied in Order)

1. **Repository Boundary**: File must be within `repo_path`
1. **Submodule Check**: File must not be in a git submodule (external repo)
1. **Pattern Exclusion**: File path must not contain excluded patterns
1. **.gitignore Rules**: File must not be ignored by .gitignore
1. **Custom Filter**: Optional user-supplied predicate must return True

A file is **excluded** if ANY layer rejects it.

## :bulb: Examples

### Example 1: Find all markdown files

```python
from pathlib import Path
from cmrlab.file_filter import get_markdown_files

repo = Path('/path/to/repo')
md_files = get_markdown_files(repo)

for md_file in md_files:
    print(f"Processing: {md_file.relative_to(repo)}")
```

### Example 2: Find files with custom filter

```python
from pathlib import Path
from cmrlab.file_filter import get_repo_files

repo = Path('/path/to/repo')

## :file_folder: Find all .txt files in docs/ directory
doc_files = get_repo_files(
    repo,
    file_filter=lambda p: p.suffix == '.txt' and 'docs' in p.parts
)
```

### Example 3: Exclude additional patterns

```python
from pathlib import Path
from cmrlab.file_filter import get_repo_files, DEFAULT_EXCLUDE_PATTERNS

repo = Path('/path/to/repo')
custom_excludes = DEFAULT_EXCLUDE_PATTERNS | {'third-party', 'vendor'}

files = get_repo_files(repo, exclude_patterns=custom_excludes)
```

### Example 4: Disable .gitignore checking

```python
from pathlib import Path
from cmrlab.file_filter import get_repo_files

repo = Path('/path/to/repo')

## Include ignored files
all_files = get_repo_files(repo, use_gitignore=False)
```

## :zap: Performance Considerations

### Optimization: git check-ignore

The system uses `git check-ignore` which is:

- **Fast**: Compiled C code, much faster than regex parsing
- **Accurate**: Follows actual git semantics
- **Fallback**: If git command fails, uses simple pattern matching

### Optimization: Lazy Evaluation

Files are discovered via generator-based `rglob()`, not loaded into memory at once.

### Optimization: Caching

For repeated operations on the same repo, consider caching results:

```python
files_cache = get_markdown_files(repo)
## Use files_cache multiple times
```

## :test_tube: Testing

Test the file_filter module:

```bash
cd /path/to/repo

## Test markdown file discovery
python3 -c "
from pathlib import Path
from src.cmrlab.file_filter import get_markdown_files
files = get_markdown_files(Path('.'))
print(f'Found {len(files)} markdown files')
for f in sorted(files)[:5]:
    print(f'  - {f}')
"

## :books: Test with docs check
cmr docs check

## Test with repo init
cmr repo init --no-validate
```

## Backward Compatibility

The implementation maintains backward compatibility:

- Existing code using `repo.get_markdown_files()` still works (it now uses `file_filter` internally)
- All existing commands and filters continue to work as before
- New filtering layers are additive and don't break existing functionality

## Future Enhancements

Potential improvements:

- [ ] Caching of file lists for large repositories
- [ ] Performance metrics/timing for file discovery
- [ ] Custom gitignore-style syntax support
- [ ] Configuration file for per-command exclude patterns
- [ ] Statistics on filtered files

## :books: References

- **Module**: [file_filter.py](../src/cmrlab/file_filter.py)
- **Integrated in**: [docs.py](../src/cmrlab/docs.py), [repo.py](../src/cmrlab/repo.py)
- **CLI Guidelines**: [CLI_GUIDELINES.md](CLI_GUIDELINES.md)
