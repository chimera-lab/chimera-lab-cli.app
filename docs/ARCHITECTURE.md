# :file_folder: Architecture

## :book: Table of Contents

- [:file_folder: Architecture](./#file_folder-architecture)
  - [:book: Table of Contents](./#book-table-of-contents)
  - [:telescope: Overview](./#telescope-overview)
  - [:building_construction: Structure](./#building_construction-structure)
    - [:building_construction: Layer Architecture](./#building_construction-layer-architecture)
    - [:building_construction: Key Patterns](./#building_construction-key-patterns)
    - [:building_construction: Markdown AST System](./#building_construction-markdown-ast-system)
  - [:triangular_ruler: Technologies](./#triangular_ruler-technologies)
  - [:books: References](./#books-references)

## :telescope: Overview

The CMR CLI is a Python command-line tool for managing chimera-lab organizations, repositories, documentation, templates, and automation rules. It provides a unified interface to work with multi-repository projects organized by semantic suffixes.

**Primary Capabilities:**

- Discover and manage repositories across chimera-lab organizations
- Create and manage GitHub issues, milestones, and labels
- Generate documentation and GraphML visualizations
- Apply templates and enforce organizational rules
- Navigate complex repository hierarchies with submodules

## :building_construction: Structure

### :building_construction: Layer Architecture

```text
┌─────────────────────────────────────────────────┐
│                   CLI Layer                      │
│  (Typer commands, argument parsing, output)     │
├─────────────────────────────────────────────────┤
│                 Service Layer                    │
│  (Business logic, orchestration, caching)       │
├─────────────────────────────────────────────────┤
│                  Types Layer                     │
│  (Pydantic models, validation, schemas)         │
├─────────────────────────────────────────────────┤
│                  Core Layer                      │
│  (Path resolution, utilities, git operations)   │
└─────────────────────────────────────────────────┘
```

### :building_construction: Key Patterns

- **Command Groups**: Typer-based with nested subgroups (config, docs, org, repo, utils)
- **Service Pattern**: Centralized services for GitHub operations, template management, settings
- **Backend Abstraction**: Pluggable GitHub backends (CLI via `gh`, API via requests)
- **Pydantic Models**: Type-safe data validation for all configurations and API responses

### :building_construction: Markdown AST System

Centralized AST-based markdown parsing replaces regex patterns.

**Core Components:**

- `MarkdownASTParser` - Parses markdown into AST tokens
- `ASTCache` - Content-based caching (SHA256) for performance
- Type-safe models: `Header`, `CodeBlock`, `Link`, `ListItem`

**Benefits:**

- ~300 lines of regex code removed
- Headers in code blocks automatically excluded
- Shared cache across validators (~6x speedup)

## :triangular_ruler: Technologies

| Technology       | Role                                    |
| ---------------- | --------------------------------------- |
| Python 3.8+      | Runtime with type hints                 |
| Typer            | CLI framework with command groups       |
| Rich             | Console output, tables, progress bars   |
| Pydantic v2      | Data validation and settings            |
| GitPython/pygit2 | Git operations and submodule handling   |
| requests         | GitHub REST API client                  |
| lxml             | Documentation parsing, graph generation |

## :books: References

- [:page_facing_up: ../README.md](../README.md)
- [:page_facing_up: STRUCTURE.md](STRUCTURE.md)
- [:page_facing_up: knowledge/cmr.knowledge.md](knowledge/cmr.knowledge.md)
