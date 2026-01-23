# Service Layer Architecture

## :book: Table of Contents

- [Service Layer Architecture](#service-layer-architecture)
  - [Overview](#overview)
  - [Architecture Layers](#architecture-layers)
  - [Recent Refactoring (2026)](#recent-refactoring-2026)
    - [Core Abstractions Added](#core-abstractions-added)
    - [Refactoring Impact](#refactoring-impact)
  - [Services](#services)
    - [GitClient (`services/git\_client.py`)](#gitclient-servicesgit_clientpy)
    - [RepositoryService (`services/repository\_service.py`)](#repositoryservice-servicesrepository_servicepy)
    - [OrgService (`services/org\_service.py`)](#orgservice-servicesorg_servicepy)
  - [Typed Models (`types/service\_models.py`)](#typed-models-typesservice_modelspy)
    - [Template Detection](#template-detection)
    - [Validation](#validation)
    - [Git Operations](#git-operations)
    - [Organization](#organization)
  - [Rendering Helpers (`utils/rendering.py`)](#rendering-helpers-utilsrenderingpy)
  - [Benefits](#benefits)
    - [Testability](#testability)
    - [Maintainability](#maintainability)
    - [Type Safety](#type-safety)
    - [Reusability](#reusability)
  - [Migration Guide](#migration-guide)
    - [Before (Old Pattern)](#before-old-pattern)
    - [After (New Pattern)](#after-new-pattern)
  - [Code Reduction](#code-reduction)
  - [Future Enhancements](#future-enhancements)
  - [Testing Examples](#testing-examples)
  - [Extension Points](#extension-points)
    - [Adding a New Service](#adding-a-new-service)
    - [Example: Adding IssueService](#example-adding-issueservice)
  - [Conclusion](#conclusion)

## Overview

The chimera-lab-cli now uses a layered architecture that separates CLI concerns from business logic. This design improves testability, maintainability, and code reuse.

## Architecture Layers

```
┌─────────────────────────────────────────────────────────────┐
│                   CLI Layer (commands/)                     │
│  • Argument parsing (Typer)                                 │
│  • User input/output (Rich)                                 │
│  • Delegates to services                                    │
│  • Uses enhanced exceptions for error handling              │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                  Service Layer (services/)                  │
│  • IssueService, LabelService, MilestoneService             │
│  • GitClient - Git/gh CLI operations                        │
│  • RepositoryService - Repository logic                     │
│  • OrgService - Organization logic                          │
│  • Uses GitHubClient, StatePersistence, core modules        │
│  • Returns typed models (Pydantic)                          │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                Core Abstractions (core/)                    │
│  • GitHubClient - Centralized API client with retry         │
│  • StatePersistence[T] - Type-safe JSON persistence         │
│  • Metadata - Unified metadata loading/saving               │
│  • Constants - Repository suffix/template mappings          │
│  • Enhanced Exceptions - Structured error handling          │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│                Foundation Layer (core/, types/)             │
│  • Walker - Repository discovery                            │
│  • Pydantic models - Data validation                        │
│  • File operations                                          │
│  • Console with emoji support                               │
└─────────────────────────────────────────────────────────────┘
```

## Recent Refactoring (2026)

The architecture was significantly improved through a comprehensive refactoring that introduced centralized abstractions:

### Core Abstractions Added

**`core/github_client.py`** - Unified GitHub API Client

- Centralized authentication and headers
- Retry logic with exponential backoff
- Rate limit handling
- Eliminates ~60 lines of duplicate token setup

**`core/state_persistence.py`** - Generic Persistence Layer

- Type-safe JSON operations with Pydantic
- Atomic writes to prevent corruption
- Generic StatePersistence[T] class
- Eliminates ~80 lines of duplicate load/save logic

**`core/metadata.py`** - Metadata Operations

- Unified metadata loading with strict/permissive modes
- Template detection and extraction
- Consistent error handling
- Eliminates 3 duplicate implementations

**`core/constants.py`** - Repository Mappings

- Centralized suffix-to-template mappings
- Single source of truth for naming conventions
- Template detection utilities

**`core/exceptions.py`** - Enhanced Error Handling

- Structured exceptions with hints
- ConfigError, GitHubAPIError, ValidationError, etc.
- Consistent error messages and exit codes

### Refactoring Impact

- **~240 lines eliminated** from duplicate patterns
- **25+ files** updated with centralized abstractions
- **Zero breaking changes** to CLI interface
- **Improved maintainability** through single responsibility
- **Type-safe operations** with generic persistence layer

## Services

### GitClient (`services/git_client.py`)

**Purpose**: Abstraction for git and gh CLI operations with testable interface.

**Key Methods**:

- `run_git_command(args, cwd, timeout)` → `GitCommandResult`
- `run_gh_command(args, cwd, timeout)` → `GitCommandResult`
- `is_git_repository(path)` → `bool`
- `get_config(key, repo_path)` → `Optional[str]`
- `set_config(key, value, repo_path)` → `bool`
- `get_template_repository_name(repo_path)` → `Optional[str]`
- `commit(repo_path, message, add_all)` → `GitCommandResult`
- `push(repo_path, remote, branch)` → `GitCommandResult`

**Benefits**:

- Centralized subprocess management
- Consistent timeout/error handling
- Mockable for unit tests

### RepositoryService (`services/repository_service.py`)

**Purpose**: Encapsulates repository-level operations (template detection, validation, file management).

**Key Methods**:

- `detect_template_from_suffix(name)` → `Optional[str]`
- `detect_template_from_git(repo_path)` → `TemplateDetectionResult`
- `detect_template(repo_path)` → `TemplateDetectionResult`
- `load_template_reference(repo_path)` → `Optional[str]`
- `save_template_reference(repo_path, template_name, template_path)` → `bool`
- `get_markdown_files(directory)` → `Set[Path]`
- `extract_headers(file_path)` → `List[str]`
- `validate_markdown_structure(repo_path, template_dir)` → `MarkdownStructureReport`
- `validate_file_headers(repo_path, template_dir, file_rel_path)` → `FileHeaderReport`
- `get_available_templates()` → `List[str]`

**Benefits**:

- Business logic separated from CLI
- Returns typed models instead of `Dict[str, Any]`
- Dependency injection (GitClient)
- Fully testable with mocks

### OrgService (`services/org_service.py`)

**Purpose**: Organization-level operations (repository listing, filtering, statistics).

**Key Methods**:

- `get_org_path()` → `Optional[str]`
- `get_all_repos()` → `List[RepoModel]`
- `get_repos_by_filter(pattern)` → `List[RepoModel]`
- `get_topic_repos()` → `List[RepoModel]`
- `get_repos_by_template(template)` → `List[RepoModel]`
- `get_template_repos()` → `List[RepoModel]`
- `get_org_stats()` → `OrgStatsResult`
- `load_repo_metadata(repo_path)` → `Optional[Dict[str, Any]]`
- `sort_repos_by_hierarchy(repos)` → `List[RepoModel]`

**Benefits**:

- Wraps Walker with typed interfaces
- Provides filtering/sorting operations
- Testable with mocked Walker

## Typed Models (`types/service_models.py`)

All service methods return typed models instead of raw dictionaries:

### Template Detection

- `TemplateDetectionResult` - Template name, detection method, confidence

### Validation

- `MarkdownStructureReport` - Missing, extra, matching files
- `FileHeaderReport` - Header validation results

### Git Operations

- `GitCommandResult` - Command output, return code, timeout status
- `RepoInitResult` - Repository initialization results

### Organization

- `OrgStatsResult` - Repository statistics and aggregations

## Rendering Helpers (`utils/rendering.py`)

Shared rendering functions for consistent CLI output:

- `render_repos_table(repos, title)` - Rich table for repositories
- `render_repos_json(repos)` - JSON output for repositories
- `render_topic_repos_table(repos, metadata_loader)` - Hierarchical topic table
- `render_topic_repos_json(repos, metadata_loader)` - Topic JSON output
- `render_markdown_structure_report(report)` - Validation report display
- `render_file_header_report(report)` - Header validation display
- `render_template_detection_result(result)` - Template detection display
- `print_success(message)` - Success message with styling
- `print_warning(message)` - Warning message with styling
- `print_error(message)` - Error message with styling
- `print_info(message)` - Info message with styling

## Benefits

### Testability

- Services use dependency injection
- Git operations mockable via GitClient
- No need for real git repositories in tests
- Example: See `tests/unit/test_*.py`

### Maintainability

- Clear separation of concerns
- CLI code focuses on argument parsing and output
- Business logic centralized in services
- Easier to locate and fix bugs

### Type Safety

- Pydantic models validate data
- IDEs provide better autocomplete
- Static analysis catches errors early
- No more `Dict[str, Any]` returns

### Reusability

- Services can be used outside CLI
- Shared rendering helpers reduce duplication
- Common patterns extracted to utilities

## Migration Guide

### Before (Old Pattern)

```python
def validate_markdown_structure(repo_path: Path, template_dir: Path) -> Dict[str, Any]:
    template_md = get_markdown_files(template_dir)
    repo_md = get_markdown_files(repo_path)
    missing = template_md - repo_md
    return {
        "missing": sorted(missing),
        "extra": sorted(extra),
        "matching": sorted(matching),
    }
```

### After (New Pattern)

```python
service = RepositoryService()
report = service.validate_markdown_structure(repo_path, template_dir)
# report is MarkdownStructureReport with typed fields
if report.is_valid:
    print("✓ Valid")
```

## Code Reduction

- **org.py**: 255 → 132 LOC (48% reduction)
- **repo.py**: 1488 → 1338 LOC (10% reduction, ongoing)

## Future Enhancements

1. **Additional Services**: IssueService, MilestoneService, LabelService
1. **Service Composition**: Services can depend on other services
1. **Async Support**: Add async methods for parallel operations
1. **Configuration**: Service configuration via dependency injection
1. **Plugins**: Allow custom service implementations

## Testing Examples

```python
# Mock GitClient for testing
mock_git_client = Mock(spec=GitClient)
mock_git_client.get_template_repository_name.return_value = "topic.template"

service = RepositoryService(git_client=mock_git_client)
result = service.detect_template_from_git(Path("/repo"))

assert result.template_name == "topic.template"
assert result.detection_method == "github_api"
```

## Extension Points

### Adding a New Service

1. Create service class in `services/`
1. Define typed models in `types/service_models.py`
1. Add rendering helpers in `utils/rendering.py`
1. Update CLI commands to use service
1. Add unit tests in `tests/unit/`

### Example: Adding IssueService

```python
class IssueService:
    def __init__(self, git_client: GitClient):
        self.git_client = git_client
    
    def create_issue(self, repo_path: Path, issue: IssueModel) -> IssueCreateResult:
        # Implementation
        pass
    
    def list_issues(self, repo_path: Path) -> List[IssueModel]:
        # Implementation
        pass
```

## Conclusion

The service layer provides a clean, testable, and maintainable architecture for chimera-lab-cli. By separating concerns and using typed models, the codebase is now easier to understand, extend, and test.
