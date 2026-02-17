# :file_folder: Repository Structure

## :book: Table of Contents

- [:file_folder: Repository Structure](./#file_folder-repository-structure)
  - [:book: Table of Contents](./#book-table-of-contents)
  - [:telescope: Overview](./#telescope-overview)
  - [:building_construction: Structure](./#building_construction-structure)
    - [:building_construction: Root Level](./#building_construction-root-level)
    - [:building_construction: Source Code (`src/cmrlab/`)](./#building_construction-source-code-srccmrlab)
    - [:building_construction: Commands (`commands/`)](./#building_construction-commands-commands)
    - [:building_construction: Services (`services/`)](./#building_construction-services-services)
    - [:building_construction: Types (`types/`)](./#building_construction-types-types)
    - [:building_construction: Core (`core/`)](./#building_construction-core-core)
    - [:building_construction: Documentation (`docs/`)](./#building_construction-documentation-docs)
  - [:books: References](./#books-references)

## :telescope: Overview

This document describes the detailed structure of the chimera-lab-cli codebase, including source modules, command groups, services, and configuration files.

## :building_construction: Structure

### :building_construction: Root Level

```text
chimera-lab-cli.app/
├── .chimera-lab/           # Repository metadata and settings
├── .github/                # Agents, prompts, skills, workflows
├── docs/                   # Technical documentation
├── src/cmrlab/             # Main Python package
├── tests/                  # Test suite
├── pyproject.toml          # Build configuration
├── README.md               # Project overview
├── CHANGELOG.md            # Version history
├── CLI_REFERENCE.md        # Complete command reference
└── LICENSE                 # MIT License
```

### :building_construction: Source Code (`src/cmrlab/`)

```text
src/cmrlab/
├── __init__.py             # Package version
├── cli.py                  # Main CLI entry point (Typer app)
├── commands/               # Command implementations
├── services/               # Business logic layer
├── types/                  # Pydantic models
├── core/                   # Core utilities (AST, config, paths)
├── validators/             # Documentation validators
├── fixers/                 # Auto-fix implementations
└── utils/                  # Shared utilities (console, formatting)
```

### :building_construction: Commands (`commands/`)

| Module          | Command Group    | Purpose                                    |
| --------------- | ---------------- | ------------------------------------------ |
| `config.py`     | `cmr config`     | Configuration management, GitHub status    |
| `docs.py`       | `cmr docs`       | Documentation validation, fixing, listing  |
| `org.py`        | `cmr org`        | Organization listing, tree views           |
| `repo.py`       | `cmr repo`       | Repository operations, template management |
| `submodules.py` | `cmr submodules` | Submodule operations                       |
| `utils.py`      | `cmr utils`      | Metrics, graphs, cache utilities           |
| `wd.py`         | `cmr wd`         | Working directory navigation               |
| `ls.py`         | `cmr ls`         | File listing by documentation status       |

### :building_construction: Services (`services/`)

```text
services/
├── org_service.py              # Organization/repository discovery
├── settings_service.py         # Settings management (.chimera-lab/)
├── template_service.py         # Template operations
├── github_operations_service.py # GitHub backend factory
└── backends/
    ├── base.py                 # Abstract backend interface
    ├── github_api_backend.py   # REST API implementation
    └── github_cli_backend.py   # gh CLI implementation
```

### :building_construction: Types (`types/`)

```text
types/
├── issues.py           # IssueModel
├── milestones.py       # MilestoneModel
├── labels.py           # LabelModel
├── repository.py       # RepositoryModel
├── settings.py         # SettingsModel
└── markdown.py         # Header, CodeBlock, Link, ListItem
```

### :building_construction: Core (`core/`)

```text
core/
├── markdown_ast.py     # AST-based markdown parser
├── ast_cache.py        # Content-based AST caching
├── path_resolver.py    # Path discovery utilities
├── typed_headers.py    # Header type definitions
└── config_loader.py    # Configuration loading
```

### :building_construction: Documentation (`docs/`)

```text
docs/
├── ARCHITECTURE.md     # Technical architecture
├── ORGANIZATION.md     # Organization structure
├── ROADMAP.md          # Development roadmap
├── STRUCTURE.md        # This file
├── knowledge/          # Knowledge base files
│   ├── automation.knowledge.md
│   ├── cmr.knowledge.md
│   ├── repository.knowledge.md
│   └── validating.knowledge.md
└── diagrams/           # Architecture diagrams
```

## :books: References

- [:page_facing_up: ARCHITECTURE.md](ARCHITECTURE.md) - Technical architecture details
- [:page_facing_up: README.md](../README.md) - Project overview
