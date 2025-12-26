# System Knowledge

## :book: Table of Contents

- [System Knowledge](#system-knowledge)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:book: Table of content](#book-table-of-content)
  - [:file_folder: Package Structure](#filefolder-package-structure)
  - [:building_construction: Core Architecture](#buildingconstruction-core-architecture)
    - [Entry Point Flow](#entry-point-flow)
    - [Command Groups](#command-groups)
    - [Walker Pattern](#walker-pattern)
    - [Type System](#type-system)
  - [:wrench: Configuration](#wrench-configuration)
    - [Environment Variables](#environment-variables)
    - [:wrench: Configuration Files](#wrench-configuration-files)
      - [Organization Level](#organization-level)
      - [Repository Level](#repository-level)
  - [:file_folder: Organization Structure Conventions](#filefolder-organization-structure-conventions)
    - [Repository Suffixes](#repository-suffixes)
    - [Hierarchy](#hierarchy)
  - [Git Integration](#git-integration)
  - [CLI Framework](#cli-framework)
  - [Build System](#build-system)

## :book: Table of content

- [Table of content](#table-of-content)
- [System Knowledge](#system-knowledge)
  - [:book: Table of content](#book-table-of-content)
  - [:file_folder: Package Structure](#filefolder-package-structure)
  - [:building_construction: Core Architecture](#buildingconstruction-core-architecture)
    - [Entry Point Flow](#entry-point-flow)
    - [Command Groups](#command-groups)
    - [Walker Pattern](#walker-pattern)
    - [Type System](#type-system)
  - [:wrench: Configuration](#wrench-configuration)
    - [Environment Variables](#environment-variables)
    - [:wrench: Configuration Files](#wrench-configuration-files)
      - [Organization Level](#organization-level)
      - [Repository Level](#repository-level)
  - [:file_folder: Organization Structure Conventions](#filefolder-organization-structure-conventions)
    - [Repository Suffixes](#repository-suffixes)
    - [Hierarchy](#hierarchy)
  - [Git Integration](#git-integration)
  - [CLI Framework](#cli-framework)
  - [Build System](#build-system)

## :book: Table of content

- [Table of content](#table-of-content)
- [Package Structure](#package-structure)
- [Core Architecture](#core-architecture)
  - [Entry Point Flow](#entry-point-flow)
  - [Command Groups](#command-groups)
  - [Walker Pattern](#walker-pattern)
  - [Type System](#type-system)
- [Configuration](#configuration)
  - [Environment Variables](#environment-variables)
  - [Configuration Files](#configuration-files)
    - [Organization Level](#organization-level)
    - [Repository Level](#repository-level)
- [Organization Structure Conventions](#organization-structure-conventions)
  - [Repository Suffixes](#repository-suffixes)
  - [Hierarchy](#hierarchy)
- [Git Integration](#git-integration)
- [CLI Framework](#cli-framework)
- [Build System](#build-system)

## :file_folder: Package Structure

```
chimera-lab-cli.app/
├── src/cmrlab/           # Main CLI package
│   ├── __init__.py       # Package version
│   ├── main.py           # Entry point
│   ├── app.py            # ChimeraLab Typer app (root)
│   ├── cwd.py            # Current working directory commands
│   ├── repo.py           # Repository management
│   ├── docs.py           # Documentation validation/fixes
│   ├── graph.py          # GraphML generation and visualization
│   ├── rules.py          # Rule checking and enforcement
│   ├── template.py       # Template management
│   ├── tree.py           # Tree visualization
│   ├── walker.py         # Path navigation and repo discovery
│   ├── utils.py          # Shared utilities (path validation, JSON ops, UI)
│   └── types/            # Pydantic models
│       ├── issues.py     # Issue models
│       ├── labels.py     # Label models
│       ├── milestones.py # Milestone models
│       ├── repository.py # Repository models
│       └── validation.py # Validation models
├── test.repository/      # SUBMODULE: chimera-lab test repository
│   └── (see note below)  # Real chimera-lab repo for CLI testing
├── pyproject.toml        # Package configuration
└── .github/              # Project documentation and agents
    ├── README.md         # Main documentation
    ├── agents/           # AI agent definitions
    ├── prompts/          # Prompt templates
    ├── knowledge/        # Knowledge base (this file)
    └── docs/             # Technical documentation
```

**IMPORTANT - test.repository/**:

- **Git Submodule**: Separate repository at `git@github.com:chimera-lab/test.repository.git`
- **Purpose**: Real chimera-lab structured repository for testing CLI functionality
- **Contains**: `.chimera-lab/` metadata, docs, proper repository structure
- **NOT**: A directory for unit test scripts
- **Usage**: Test subject for commands like `cmr docs check`, `cmr repo sync`, `cmr repo setup`
- **Scripts**: Test scripts are INSIDE test.repository, testing the CLI from outside perspective

## :building_construction: Core Architecture

### Entry Point Flow

1. **main.py** → Defines `main()` function
1. **app.py** → `ChimeraLab(Typer)` class aggregates command groups
1. Command groups (`cwd`, `repo`, etc.) → Registered via `add_typer()`

### Command Groups

Each module (cwd, repo, docs, etc.) is a `Typer` instance with:

- `@callback()` → Group-level help/context
- `@command()` → Individual commands

### Walker Pattern

`Walker` class provides path navigation:

- `get_org_path()` → Find organization root (looks for `.chimera-lab/` directory)
- `get_repo_path()` → Find repository root
- `get_repos()` → Recursively iterate repositories with submodules
- Uses environment variable fallback: `CHIMERA_LAB_CLI_ORG_PATH`

### Type System

Pydantic models for data validation:

- `IssueModel` / `IssueCollection`
- `LabelModel` / `LabelCollection`
- `MilestoneModel` / `MilestoneCollection`
- `RepoModel` → Repository metadata (name, path, template, level, parent)

## :wrench: Configuration

### Environment Variables

| Variable | Purpose | Default |
|----------|---------|---------|
| `CHIMERA_LAB_CLI_ORG_PATH` | Organization root path | Current directory walk-up search |
| `CHIMERA_LAB_CLI_GITHUB_API` | GitHub API token/config | - |

### :wrench: Configuration Files

#### Organization Level

**Directory Structure**:

```
${ORG_PATH}/.chimera-lab/
├── config/
│   ├── labels.json        # Default labels by category
│   ├── milestones.json    # Default milestone stages
│   └── repo.json          # Planned/ignored repositories
├── domains/
│   └── domains.json       # Organization domain structure
├── repositories/
│   ├── repos.graphml      # Repository graph cache
│   └── templates.graphml  # Template relationships
└── utils/
    ├── aliases                              # Shell aliases
    ├── bulk-rebuild-repo-with-template.sh   # Bulk template updates
    ├── git_commit_submodules.sh             # Commit all submodules
    ├── git_update_submodules.sh             # Update all submodules
    ├── github_create_issues_milestones.sh   # Bulk issue creation
    ├── github_create_labels.sh              # Bulk label creation
    ├── github_create_milestones.sh          # Bulk milestone creation
    ├── rebuild-repo-with-template.sh        # Single repo template update
    ├── target_repositories.json             # Repositories for bulk operations
    └── milestones.json                      # Milestone definitions
```

**`${ORG_PATH}/.chimera-lab/config/labels.json`**

- Label definitions by category (common, general, infrastructure, interface, embedded, study)
- Used as defaults for all repositories
- Full reference: [labels-org.json](/.github/docs/reference/labels-org.json)

**`${ORG_PATH}/.chimera-lab/config/milestones.json`**

- Default milestone stages (1-Ideating through 7-Releasing)
- Used when repository doesn't have custom milestones
- Full reference: [milestones-default.json](/.github/docs/reference/milestones-default.json)

**`${ORG_PATH}/.chimera-lab/config/repo.json`**

- Lists planned repositories (not yet created)
- Lists ignored repositories (excluded from operations)

**`${ORG_PATH}/.chimera-lab/domains/domains.json`**

- Organization domain hierarchy
- Maps topics to subtopics and repositories

**`${ORG_PATH}/.github/` files**:

- `README.md` - Organization overview
- `RULES.md` - Complete organization rules and conventions
- `labels.json` - Alternative label definitions
- `*.puml` - PlantUML diagrams

#### Repository Level

**`${REPO_PATH}/.chimera-lab/meta.json`**

- Repository-specific metadata

**`${REPO_PATH}/.chimera-lab/issues.json`**

- Issue definitions for `repo issues` command

**`${REPO_PATH}/.chimera-lab/milestones.json`**

- Milestone definitions for `repo milestones` command

**`${REPO_PATH}/.chimera-lab/labels.json`**

- Label definitions for `repo labels` command

## :file_folder: Organization Structure Conventions

### Repository Suffixes

| Suffix | Purpose | Example |
|--------|---------|---------|
| `.topic` | Knowledge/study topic | `devops.topic` |
| `.project` | Dedicated project repository | `chimera-lab-blog.project` |
| `.app` | Application | `chimera-lab-cli.app` |
| `.package` | Reusable package/library | `chimera-lab-laravel.package` |
| `.scaffold` | Scaffold/boilerplate | `wordpress-plugin-abstraction.scaffold` |
| `.template` | Repository template | `laravel_app.template` |

### Hierarchy

- **Organization** → Root repository (super-repository with submodules)
  - **Topics** → Categorized knowledge areas
  - **Projects** → Individual projects with dedicated repositories
  - **Templates** → Reusable repository templates
  - **Guides** → Documentation and guides
  - **Terms** → Glossary and terminology

## Git Integration

- Uses `GitPython` library
- Supports submodule traversal
- Detects `.chimera-lab/` marker directories
- Repository templates via GitHub template mechanism

## CLI Framework

- **Typer** → CLI framework (built on Click)
- **Rich** → Terminal output formatting, tables, colors
- **Pydantic** → Data validation and serialization

## Build System

- `setuptools` with `setuptools-scm` for versioning
- Editable install: `pip install -e .`
- Entry point: `cmrlab.main:main` → `cmr` command
