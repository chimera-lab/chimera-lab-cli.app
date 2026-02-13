---
name: cmr
description: CMR CLI tool knowledge and usage patterns
---

# :file_folder: CMR CLI Knowledge

## :book: Table of Contents

- [:file_folder: CMR CLI Knowledge](./#file_folder-cmr-cli-knowledge)
  - [:book: Table of Contents](./#book-table-of-contents)
  - [:telescope: Overview](./#telescope-overview)
  - [:triangular_ruler: Technologies](./#triangular_ruler-technologies)
  - [:building_construction: Structure](./#building_construction-structure)
    - [:building_construction: Command Groups](./#building_construction-command-groups)
    - [:building_construction: Commands & Subcommands](./#building_construction-commands-subcommands)
      - [:building_construction: cmr config](./#building_construction-cmr-config)
      - [:building_construction: cmr docs](./#building_construction-cmr-docs)
      - [:building_construction: cmr ls](./#building_construction-cmr-ls)
      - [:building_construction: cmr org](./#building_construction-cmr-org)
      - [:building_construction: cmr repo](./#building_construction-cmr-repo)
      - [:building_construction: cmr submodules](./#building_construction-cmr-submodules)
      - [:building_construction: cmr utils](./#building_construction-cmr-utils)
      - [:building_construction: cmr wd](./#building_construction-cmr-wd)
  - [:compass: Guides](./#compass-guides)
    - [:compass: Step: Discover repositories](./#compass-step-discover-repositories)
    - [:compass: Step: Manage documentation](./#compass-step-manage-documentation)
    - [:compass: Step: Manage skills](./#compass-step-manage-skills)
    - [:compass: Step: GitHub resources](./#compass-step-github-resources)
    - [:compass: Step: Submodule management](./#compass-step-submodule-management)
  - [:hammer_and_wrench: Common Problems](./#hammer_and_wrench-common-problems)
  - [:books: References](./#books-references)

## :telescope: Overview

The CMR CLI (`cmr`) automates chimera-lab repositories managing documentation validation, milestones, issues, labels, and git operations for submodules and templates. It unifies discovery, GitHub resources, and template workflows.

## :triangular_ruler: Technologies

- Requires Python 3.8+ and an editable install from the CLI source.
- After installation run `cmr --help` to verify entry points.
- Optional GitHub auth: prefer `gh auth login`; fallback token via `CHIMERA_LAB_CLI_GITHUB_API`.

```bash
source chimera-lab-cli.app/.venv/bin/activate
pip install -e .
cmr --help
cmr config github status
```

## :building_construction: Structure

### :building_construction: Command Groups

| Group | Description |
|-------|-------------|
| `config` | Repository and organization configuration |
| `docs` | Documentation: list, validate, fix, agents, knowledge, prompts, skills |
| `ls` | List files by documentation status |
| `org` | Organization-wide discovery (table, json, tree, graphml) |
| `repo` | Repository operations (init, status, issues, milestones, labels, templates) |
| `submodules` | Git submodule management (update, commit, status, sync) |
| `utils` | Cache, graph, and metric utilities |
| `wd` | Working directory navigation |

### :building_construction: Commands & Subcommands

#### :building_construction: cmr config

| Subcommand | Description |
|------------|-------------|
| `github status` | Show GitHub backend selection and authentication status |
| `headers show` | Show current header validation configuration |
| `org` | Manage organization configuration files and settings |
| `repo` | Manage repository-level configuration and metadata |

#### :building_construction: cmr docs

| Subcommand | Description |
|------------|-------------|
| `list` | List documentation files by category with filtering options |
| `validate` | Validate documentation with category selection and single-file support |
| `fix` | Auto-fix documentation issues |
| `agents` | Manage AI agents: list, show, install, update, validate |
| `headers` | Header validation: validate, list-typed |
| `knowledge` | Manage knowledge base: list, show, install, update, validate |
| `prompts` | Manage prompt templates: list, show, install, update, validate |
| `skills` | Manage agent skills: list, show, create, install, validate |
| `templates` | Template variables: format, preview, validate, apply-rules |

#### :building_construction: cmr ls

List files grouped by documentation status. Supports `--all`, `--size`, `--include-github`, `--no-docs`, `--no-files`, `--no-folders`, `--no-submodules`.

#### :building_construction: cmr org

| Subcommand | Description |
|------------|-------------|
| `list` | List organization repositories (table, JSON, tree, graphml) |
| `topic` | Show topic repositories with hierarchy |
| `tree` | Display repository hierarchy tree |

#### :building_construction: cmr repo

| Subcommand | Description |
|------------|-------------|
| `create` | Create a new chimera-lab repository on GitHub using gh CLI |
| `init` | Initialize chimera-lab structure in an existing repository |
| `deinit` | Remove chimera-lab structure (`--keep-metadata` to retain settings) |
| `status` | Show repository status and chimera-lab configuration |
| `sync` | Synchronize repository with its template |
| `issues` | GitHub issues: info, init, plan, create, update, delete, pull, push, sync |
| `milestones` | GitHub milestones: info, init, plan, create, update, delete, pull, push, sync |
| `labels` | GitHub labels: info, init, plan, create, update, delete, pull, push, sync |
| `template` | Template files: list, install, validate, update, reset |

#### :building_construction: cmr submodules

| Subcommand | Description |
|------------|-------------|
| `update` | Update git submodules |
| `commit` | Commit changes in all submodules (if dirty) |
| `status` | Show branch, commit, dirty state, and ahead/behind for submodules |
| `sync` | Run update → commit → push across all submodules |

#### :building_construction: cmr utils

| Subcommand | Description |
|------------|-------------|
| `cache stats` | Display cache statistics |
| `cache invalidate` | Invalidate (delete) cache entries |
| `cache cleanup` | Remove expired cache entries |
| `graph agents` | Agent graphs: relation, structure |
| `graph docs` | Documentation graph visualizations |
| `graph repo` | Repository graph visualizations |
| `graph template` | Template graph visualizations |
| `metric agents` | Agent metrics: list, overview |
| `metric docs` | Documentation statistical metrics |
| `metric repo` | Repository statistical metrics |
| `metric template` | Template statistical metrics |

#### :building_construction: cmr wd

| Subcommand | Description |
|------------|-------------|
| `[target]` | Navigate to repository by name (optional argument) |
| `org` | Show organization path configured for the workspace |
| `repo` | Show repository path for the current working directory |

## :compass: Guides

### :compass: Step: Discover repositories

```bash
cmr org list        # Table view
cmr org tree        # Tree hierarchy
cmr org list --json # JSON output
```

### :compass: Step: Manage documentation

```bash
cmr docs list -c agents       # List agents
cmr docs validate             # Validate all
cmr docs validate README.md   # Validate single file
cmr docs fix --dry-run        # Preview fixes
cmr docs fix                  # Apply fixes
```

### :compass: Step: Manage skills

```bash
cmr docs skills list          # List available skills
cmr docs skills create myskill # Create new skill
cmr docs skills validate      # Validate skill documents
```

### :compass: Step: GitHub resources

```bash
cmr repo issues info          # Show issues with sync status
cmr repo issues pull          # Pull from GitHub
cmr repo issues plan "Title"  # Plan new issue locally
cmr repo issues push          # Push to GitHub
cmr repo milestones info      # Show milestones
cmr repo labels info          # Show labels
```

### :compass: Step: Submodule management

```bash
cmr submodules status         # Show submodule state
cmr submodules update         # Update all submodules
cmr submodules sync           # Full sync (update, commit, push)
```

## :hammer_and_wrench: Common Problems

- If GitHub operations fail, run `cmr config github status` and authenticate with `gh auth login`.
- Ensure you are inside a repository with `.chimera-lab/` metadata for repo-scoped commands.
- Use `--help` on any command to inspect arguments and flags.

## :books: References

- [:page_facing_up: ../../README.md](../../README.md)
- [:page_facing_up: ../STRUCTURE.md](../STRUCTURE.md)
- [:page_facing_up: ../ORGANIZATION.md](../ORGANIZATION.md)
