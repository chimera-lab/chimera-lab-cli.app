# Commands Knowledge

## :book: Table of Contents

- [Commands Knowledge](#commands-knowledge)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:book: Table of content](#book-table-of-content)
  - [:file_folder: Command Structure](#filefolder-command-structure)
  - [Command Groups](#command-groups)
    - [:file_folder: `cwd` - Current Working Directory](#filefolder-cwd---current-working-directory)
      - [`cmr cwd org [PATH]`](#cmr-cwd-org-path)
      - [`cmr cwd repo [PATH]`](#cmr-cwd-repo-path)
    - [`repo` - Repository Management](#repo---repository-management)
      - [`cmr repo init <name> --template <template-type>` :NEW_button:](#cmr-repo-init-name---template-template-type)
      - [`cmr repo sync [PATH] [OPTIONS]` :NEW_button:](#cmr-repo-sync-path-options)
      - [:warning: `cmr repo issues`](#warning-cmr-repo-issues)
      - [`cmr repo milestones`](#cmr-repo-milestones)
      - [`cmr repo labels [TYPES...]`](#cmr-repo-labels-types)
    - [`submodules` - Git Submodule Management](#submodules---git-submodule-management)
      - [`cmr submodules update`](#cmr-submodules-update)
    - [:file_folder: `cd` - Directory Navigation](#filefolder-cd---directory-navigation)
      - [`cmr cd [REPOSITORY]`](#cmr-cd-repository)
    - [:books: `docs` - Documentation Management](#books-docs---documentation-management)
      - [:books: `cmr docs check [PATH]`](#books-cmr-docs-check-path)
      - [:books: `cmr docs fix`](#books-cmr-docs-fix)
      - [:books: `cmr docs sync [PATH]` :NEW_button:](#books-cmr-docs-sync-path)
    - [`template` - Template Management](#template---template-management)
      - [`cmr template update [MANIFEST] DEST [OPTIONS]`](#cmr-template-update-manifest-dest-options)
    - [`rules` - Rule Enforcement](#rules---rule-enforcement)
      - [`cmr rules check`](#cmr-rules-check)
      - [`cmr rules fix`](#cmr-rules-fix)
    - [`graph` - Visualization and Analytics](#graph---visualization-and-analytics)
      - [`cmr graph level`](#cmr-graph-level)
      - [`cmr graph all`](#cmr-graph-all)
      - [`cmr graph network`](#cmr-graph-network)
      - [`cmr graph templates`](#cmr-graph-templates)
      - [`cmr graph commits`](#cmr-graph-commits)
      - [`cmr graph tree`](#cmr-graph-tree)
      - [`cmr graph terms`](#cmr-graph-terms)
    - [`tree` - Tree View](#tree---tree-view)
      - [`cmr tree`](#cmr-tree)
    - [`terms` - Terminology Management](#terms---terminology-management)
      - [`cmr terms search [TERM]`](#cmr-terms-search-term)
      - [`cmr terms list`](#cmr-terms-list)
      - [`cmr terms link [TERM]`](#cmr-terms-link-term)
    - [`workspace` - Workspace Management](#workspace---workspace-management)
      - [`cmr workspace create [NAME]`](#cmr-workspace-create-name)
      - [`cmr workspace delete [NAME]`](#cmr-workspace-delete-name)
      - [`cmr workspace checkout [NAME]`](#cmr-workspace-checkout-name)
    - [`project` - Project Management](#project---project-management)
      - [:warning: `cmr project issues`](#warning-cmr-project-issues)
      - [:books: `cmr project docs`](#books-cmr-project-docs)
      - [`cmr project plan`](#cmr-project-plan)
    - [`org` - Organization Management](#org---organization-management)
      - [`cmr org list`](#cmr-org-list)
      - [`cmr org sync [OPTIONS]` :NEW_button:](#cmr-org-sync-options)
      - [`cmr org topic`](#cmr-org-topic)
      - [`cmr org terms`](#cmr-org-terms)
      - [:book: `cmr org guides`](#book-cmr-org-guides)
      - [`cmr org projects`](#cmr-org-projects)
  - [Common Patterns](#common-patterns)
    - [:wrench: JSON Configuration Files](#wrench-json-configuration-files)
    - [Path Resolution](#path-resolution)
    - [GitHub Integration](#github-integration)
    - [Output Styling](#output-styling)

## :book: Table of content

- [Table of content](#table-of-content)
- [Commands Knowledge](#commands-knowledge)
  - [:book: Table of content](#book-table-of-content)
  - [:file_folder: Command Structure](#filefolder-command-structure)
  - [Command Groups](#command-groups)
    - [:file_folder: `cwd` - Current Working Directory](#filefolder-cwd---current-working-directory)
      - [`cmr cwd org [PATH]`](#cmr-cwd-org-path)
      - [`cmr cwd repo [PATH]`](#cmr-cwd-repo-path)
    - [`repo` - Repository Management](#repo---repository-management)
      - [`cmr repo init <name> --template <template-type>` :NEW_button:](#cmr-repo-init-name---template-template-type)
      - [`cmr repo sync [PATH] [OPTIONS]` :NEW_button:](#cmr-repo-sync-path-options)
      - [:warning: `cmr repo issues`](#warning-cmr-repo-issues)
      - [`cmr repo milestones`](#cmr-repo-milestones)
      - [`cmr repo labels [TYPES...]`](#cmr-repo-labels-types)
    - [`submodules` - Git Submodule Management](#submodules---git-submodule-management)
      - [`cmr submodules update`](#cmr-submodules-update)
    - [:file_folder: `cd` - Directory Navigation](#filefolder-cd---directory-navigation)
      - [`cmr cd [REPOSITORY]`](#cmr-cd-repository)
    - [:books: `docs` - Documentation Management](#books-docs---documentation-management)
      - [:books: `cmr docs check [PATH]`](#books-cmr-docs-check-path)
      - [:books: `cmr docs fix`](#books-cmr-docs-fix)
      - [:books: `cmr docs sync [PATH]` :NEW_button:](#books-cmr-docs-sync-path)
    - [`template` - Template Management](#template---template-management)
      - [`cmr template update [MANIFEST] DEST [OPTIONS]`](#cmr-template-update-manifest-dest-options)
    - [`rules` - Rule Enforcement](#rules---rule-enforcement)
      - [`cmr rules check`](#cmr-rules-check)
      - [`cmr rules fix`](#cmr-rules-fix)
    - [`graph` - Visualization and Analytics](#graph---visualization-and-analytics)
      - [`cmr graph level`](#cmr-graph-level)
      - [`cmr graph all`](#cmr-graph-all)
      - [`cmr graph network`](#cmr-graph-network)
      - [`cmr graph templates`](#cmr-graph-templates)
      - [`cmr graph commits`](#cmr-graph-commits)
      - [`cmr graph tree`](#cmr-graph-tree)
      - [`cmr graph terms`](#cmr-graph-terms)
    - [`tree` - Tree View](#tree---tree-view)
      - [`cmr tree`](#cmr-tree)
    - [`terms` - Terminology Management](#terms---terminology-management)
      - [`cmr terms search [TERM]`](#cmr-terms-search-term)
      - [`cmr terms list`](#cmr-terms-list)
      - [`cmr terms link [TERM]`](#cmr-terms-link-term)
    - [`workspace` - Workspace Management](#workspace---workspace-management)
      - [`cmr workspace create [NAME]`](#cmr-workspace-create-name)
      - [`cmr workspace delete [NAME]`](#cmr-workspace-delete-name)
      - [`cmr workspace checkout [NAME]`](#cmr-workspace-checkout-name)
    - [`project` - Project Management](#project---project-management)
      - [:warning: `cmr project issues`](#warning-cmr-project-issues)
      - [:books: `cmr project docs`](#books-cmr-project-docs)
      - [`cmr project plan`](#cmr-project-plan)
    - [`org` - Organization Management](#org---organization-management)
      - [`cmr org list`](#cmr-org-list)
      - [`cmr org sync [OPTIONS]` :NEW_button:](#cmr-org-sync-options)
      - [`cmr org topic`](#cmr-org-topic)
      - [`cmr org terms`](#cmr-org-terms)
      - [:book: `cmr org guides`](#book-cmr-org-guides)
      - [`cmr org projects`](#cmr-org-projects)
  - [Common Patterns](#common-patterns)
    - [:wrench: JSON Configuration Files](#wrench-json-configuration-files)
    - [Path Resolution](#path-resolution)
    - [GitHub Integration](#github-integration)
    - [Output Styling](#output-styling)

## :book: Table of content

- [Table of content](#table-of-content)
- [Command Structure](#command-structure)
- [Command Groups](#command-groups)
  - [`cwd` - Current Working Directory](#cwd---current-working-directory)
    - [`cmr cwd org [PATH]`](#cmr-cwd-org-path)
    - [`cmr cwd repo [PATH]`](#cmr-cwd-repo-path)
  - [`repo` - Repository Management](#repo---repository-management)
    - [`cmr repo init <name> --template <template-type>` 🆕](#cmr-repo-init-name---template-template-type)
    - [`cmr repo sync [PATH] [OPTIONS]` 🆕](#cmr-repo-sync-path-options)
    - [`cmr repo issues`](#cmr-repo-issues)
    - [`cmr repo milestones`](#cmr-repo-milestones)
    - [`cmr repo labels [TYPES...]`](#cmr-repo-labels-types)
  - [`submodules` - Git Submodule Management](#submodules---git-submodule-management)
    - [`cmr submodules update`](#cmr-submodules-update)
  - [`cd` - Directory Navigation](#cd---directory-navigation)
    - [`cmr cd [REPOSITORY]`](#cmr-cd-repository)
  - [`docs` - Documentation Management](#docs---documentation-management)
    - [`cmr docs check [PATH]`](#cmr-docs-check-path)
    - [`cmr docs fix`](#cmr-docs-fix)
    - [`cmr docs sync [PATH]` 🆕](#cmr-docs-sync-path)
  - [`template` - Template Management](#template---template-management)
    - [`cmr template update [MANIFEST] DEST [OPTIONS]`](#cmr-template-update-manifest-dest-options)
  - [`rules` - Rule Enforcement](#rules---rule-enforcement)
    - [`cmr rules check`](#cmr-rules-check)
    - [`cmr rules fix`](#cmr-rules-fix)
  - [`graph` - Visualization and Analytics](#graph---visualization-and-analytics)
    - [`cmr graph level`](#cmr-graph-level)
    - [`cmr graph all`](#cmr-graph-all)
    - [`cmr graph network`](#cmr-graph-network)
    - [`cmr graph templates`](#cmr-graph-templates)
    - [`cmr graph commits`](#cmr-graph-commits)
    - [`cmr graph tree`](#cmr-graph-tree)
    - [`cmr graph terms`](#cmr-graph-terms)
  - [`tree` - Tree View](#tree---tree-view)
    - [`cmr tree`](#cmr-tree)
  - [`terms` - Terminology Management](#terms---terminology-management)
    - [`cmr terms search [TERM]`](#cmr-terms-search-term)
    - [`cmr terms list`](#cmr-terms-list)
    - [`cmr terms link [TERM]`](#cmr-terms-link-term)
  - [`workspace` - Workspace Management](#workspace---workspace-management)
    - [`cmr workspace create [NAME]`](#cmr-workspace-create-name)
    - [`cmr workspace delete [NAME]`](#cmr-workspace-delete-name)
    - [`cmr workspace checkout [NAME]`](#cmr-workspace-checkout-name)
  - [`project` - Project Management](#project---project-management)
    - [`cmr project issues`](#cmr-project-issues)
    - [`cmr project docs`](#cmr-project-docs)
    - [`cmr project plan`](#cmr-project-plan)
  - [`org` - Organization Management](#org---organization-management)
    - [`cmr org list`](#cmr-org-list)
    - [`cmr org sync [OPTIONS]` 🆕](#cmr-org-sync-options)
    - [`cmr org topic`](#cmr-org-topic)
    - [`cmr org terms`](#cmr-org-terms)
    - [`cmr org guides`](#cmr-org-guides)
    - [`cmr org projects`](#cmr-org-projects)
- [Common Patterns](#common-patterns)
  - [JSON Configuration Files](#json-configuration-files)
  - [Path Resolution](#path-resolution)
  - [GitHub Integration](#github-integration)
  - [Output Styling](#output-styling)

## :file_folder: Command Structure

```
cmr [GROUP] [COMMAND] [OPTIONS] [ARGUMENTS]
```

All command groups support `--help` for detailed information.

## Command Groups

### :file_folder: `cwd` - Current Working Directory

Display organization and repository paths.

#### `cmr cwd org [PATH]`

Shows organization root path.

- Walks up directory tree looking for `.chimera-lab/` marker
- Falls back to `CHIMERA_LAB_CLI_ORG_PATH` environment variable

#### `cmr cwd repo [PATH]`

Shows repository root path.

- Identifies repository within organization structure

### `repo` - Repository Management

Manage repository lifecycle, issues, milestones, and labels.

#### `cmr repo init <name> --template <template-type>` 🆕

Initializes a new repository from a template.

**Arguments**:

- `name` - Repository name (e.g., `new-feature.overview`)
- `--template` - Template to use (e.g., `overview.template`, `app.template`)

**Behavior**:

- Creates complete repository structure
- Generates .chimera-lab/ metadata files
- Creates .github/ directory with templates
- Initializes docs/ with standard documentation
- Applies variable substitution (name, description, etc)
- Optionally initializes Git repository

**Examples**:

```bash

## :clipboard: Create new overview

cmr repo init blockchain.overview --template overview.template

## Create new app

cmr repo init my-tool.app --template app.template

## Create new project

cmr repo init website-redesign.project --template project.template
```

#### `cmr repo sync [PATH] [OPTIONS]` 🆕

Synchronizes repository files with its template.

**Arguments**:

- `PATH` - Repository path (default: current directory)

**Options**:

- `--dry-run` - Preview changes without applying (default: true)
- `--execute` - Apply changes (required to actually sync)
- `--skip-existing` - Only add missing files (default)
- `--overwrite` - Update all template files
- `--interactive` - Ask for each conflict

**Behavior**:

- Detects template from .chimera-lab/meta.json
- Compares repository files with template
- Respects .chimera-lab/settings.json skip_files
- Shows rich diff preview in dry-run
- Applies changes based on strategy

**Sync Strategies**:

| File State | --skip-existing | --overwrite | --interactive |
|------------|----------------|-------------|---------------|
| Missing | ✅ Add | ✅ Add | Ask to add |
| Exists, unchanged | Skip | Overwrite | Ask |
| Exists, modified | Skip | Overwrite | Show diff, ask |
| In skip_files | Always skip | Always skip | Always skip |

**Examples**:

```bash

## Preview changes

cmr repo sync

## Apply changes

cmr repo sync --execute

## Force update all template files

cmr repo sync --overwrite --execute

## Interactive mode

cmr repo sync --interactive --execute

## Sync specific repository

cmr repo sync ../other-repo --execute
```

#### :warning: `cmr repo issues`

Creates/syncs issues from `./.chimera-lab/issues.json`

- Requires: `IssueCollection` JSON format
- Fields: `title`, `id`, `milestone`, `estimate_hours`, `is_created`

#### `cmr repo milestones`

Creates/syncs milestones from JSON template.

- Sources: `${REPO_PATH}/.chimera-lab/milestones.json` or org-level

#### `cmr repo labels [TYPES...]`

Creates/syncs labels from JSON template.

- Accepts multiple label types as arguments

### `submodules` - Git Submodule Management

#### `cmr submodules update`

Updates all submodules recursively.

- Includes reverse updates for nested super-repositories

### :file_folder: `cd` - Directory Navigation

#### `cmr cd [REPOSITORY]`

Changes to specified repository directory.

- Searches organization recursively
- Repository need not be in current directory

### :books: `docs` - Documentation Management

Validate and maintain documentation quality across repositories.

#### :books: `cmr docs check [PATH]`

Validates documentation quality and template compliance.

**Options**:

- `--strict` - Fail on warnings (exit code 1)
- `--check-external` - Validate external links (HTTP/HTTPS)

**Validation Rules**:

1. **README Validation**

   - README.md must exist in repository root
   - Must contain template version comment: `<!--(version=X.Y.Z)-->`
   - Minimum content length (50 characters)

1. **Template Compliance**

   - Compare against `.github/.template` files
   - All template files must exist in repository
   - All template headers must be present
   - Warn if content unchanged from template

1. **Header Format**

   - Headers must start with approved emoji prefixes:
     - `:loudspeaker:` Introduction
     - `:inbox_tray:` Installation
     - `:keyboard:` Usage
     - `:wrench:` Configuration
     - `:chains:` Dependencies
     - `:paperclip:` Appendix
     - `:book:` Documentation
     - `:hammer_and_wrench:` Development
     - `:busts_in_silhouette:` Contributing

1. **Link Prefix Rules**

   - External links: `:globe_with_meridians:` prefix
     - Example: `[:globe_with_meridians: Python Docs](https://docs.python.org)`
   - Chimera-lab repos: `:open_file_folder:` prefix
     - Example: `[:open_file_folder: chimera-lab/cli](https://github.com/chimera-lab/chimera-lab-cli)`
   - Other repos: `:file_folder:` prefix
     - Example: `[:file_folder: python/cpython](https://github.com/python/cpython)`
   - Term references: `:mag:` prefix
     - Example: `[:mag: Repository](https://github.com/chimera-lab/template.topic#repository)`
   - Internal anchors: Use header emoji
     - Example: `[:paperclip: Appendix](#paperclip-appendix)`

1. **Docstring Validation**

   - All public functions/classes must have docstrings
   - Private functions (starting with `_`) are skipped
   - Excludes: `.venv/`, `__pycache__/`, `src/`, `.git/`, `egg-info/`

1. **Metadata Validation**

   - `.chimera-lab/meta.json` should exist
   - Required fields: `repo`, `org`
   - Valid JSON structure

1. **Topic Template Submodules** (for `topic.template` repos)

   - Must have `## submodules` section
   - Each submodule must have corresponding header
   - Section should include intro from submodule README

**Output**:

- Rich formatted table with severity, type, file, line, message
- Relative paths from execution directory
- Summary: total errors and warnings
- Exit code 1 if errors found, or warnings with `--strict`

**Examples**:

```bash

## :file_folder: Check current directory

cmr docs check

## Check specific repository

cmr docs check /path/to/repo

## Strict mode (fail on warnings)

cmr docs check --strict

## Include external link validation

cmr docs check --check-external
```

#### :books: `cmr docs fix`

Automatically fixes documentation issues.

#### :books: `cmr docs sync [PATH]` 🆕

Synchronizes standard documentation files only.

**Arguments**:

- `PATH` - Repository path (default: current directory)

**Behavior**:

- Focuses on docs/ directory and root documentation
- Creates missing standard files:
  - CONTRIBUTING.md
  - CODE_OF_CONDUCT.md
  - SECURITY.md
  - README.md (if missing)
- Preserves existing content
- Uses correct template based on repository type
- Dry-run by default

**Examples**:

```bash

## :books: Sync docs in current repo

cmr docs sync

## :books: Sync docs in specific repo

cmr docs sync ../other-repo

## Execute sync

cmr docs sync --execute
```

### `template` - Template Management

#### `cmr template update [MANIFEST] DEST [OPTIONS]`

Applies a template manifest to a destination repository.

- Applies template inheritance and migrations

### `rules` - Rule Enforcement

#### `cmr rules check`

Validates repository against organization rules.

#### `cmr rules fix`

Applies automatic fixes for rule compliance.

### `graph` - Visualization and Analytics

Generate GraphML and visualizations.

#### `cmr graph level`

Shows hierarchical level of repository/project.

#### `cmr graph all`

Complete graph of projects, repositories, templates.

#### `cmr graph network`

Network graph of project/template connections.

#### `cmr graph templates`

Template-repository relationships.

#### `cmr graph commits`

Commit history visualization.

#### `cmr graph tree`

Hierarchical tree of projects.

#### `cmr graph terms`

Term relationships between projects.

**Output Formats**:

- `--output json` → JSON data
- `--output table` → Rich table
- `--output text` → Plain text
- `--output graphml` → GraphML XML

### `tree` - Tree View

#### `cmr tree`

Displays repository/organization tree structure.

### `terms` - Terminology Management

#### `cmr terms search [TERM]`

Searches for specific term.

#### `cmr terms list`

Lists all defined terms.

#### `cmr terms link [TERM]`

Returns term documentation link.

### `workspace` - Workspace Management

#### `cmr workspace create [NAME]`

Creates new workspace configuration.

- Paths, environment variables, VSCode setup

#### `cmr workspace delete [NAME]`

Removes existing workspace.

#### `cmr workspace checkout [NAME]`

Activates workspace.

- Adjusts paths, environment, application/browser tabs

### `project` - Project Management

#### :warning: `cmr project issues`

Creates/syncs project-specific issues.

#### :books: `cmr project docs`

Validates/fixes project documentation.

#### `cmr project plan`

Generates project planning.

- Based on milestones, templates, rules

### `org` - Organization Management

#### `cmr org list`

Lists all repositories under organization.

**Output**:

- Rich table with: Name, Template, Level, Path
- Sorted by level and name
- Can filter by pattern

**Examples**:

```bash

## List all repos

cmr org list

## Filter by name

cmr org list cli
```

#### `cmr org sync [OPTIONS]` 🆕

Bulk synchronization across organization repositories.

**Options**:

- `--dry-run` - Preview changes without applying (default: true)
- `--execute` - Apply changes (required to actually sync)
- `--filter <pattern>` - Filter repositories by suffix or pattern
- `--skip-existing` - Only add missing files (default)
- `--overwrite` - Update all template files
- `--jobs <N>` - Parallel processing (default: 4)

**Behavior**:

- Applies `repo sync` to all matching repositories
- Supports filtering by:
  - Suffix: `.topic`, `.project`, `.app`, `.overview`, etc.
  - Pattern: Glob-style matching (e.g., `cli*`)
- Shows progress bar with Rich
- Continues on per-repo failures
- Generates summary report

**Examples**:

```bash

## Preview sync for all repos

cmr org sync --dry-run

## Sync all repos

cmr org sync --execute

## Sync only projects

cmr org sync --filter .project --execute

## Sync repos matching pattern

cmr org sync --filter "cli*" --execute

## Force update with parallel processing

cmr org sync --overwrite --jobs 8 --execute
```

#### `cmr org topic`

Manages organization topics.

#### `cmr org terms`

Manages organization terms.

#### :book: `cmr org guides`

Manages organization guides.

#### `cmr org projects`

Manages organization projects.

## Common Patterns

### :wrench: JSON Configuration Files

All JSON configs use Pydantic validation:

```json
{
  "items": [
    { "title": "...", "id": 1, "milestone": "v1.0.0" }
  ]
}
```

### Path Resolution

1. Check current directory upward for `.chimera-lab/`
1. Fall back to `CHIMERA_LAB_CLI_ORG_PATH`
1. Use Walker class for recursive searches

### GitHub Integration

- Requires `gh` CLI installed and authenticated
- API token via `CHIMERA_LAB_CLI_GITHUB_API`

### Output Styling

- Uses Rich library for formatting
- Colors: `[red]`, `[green]`, `[yellow]`
- Tables, trees, progress bars supported
