# CMR CLI Command Structure

## :book: Table of Contents

- [CMR CLI Command Structure](#cmr-cli-command-structure)
  - [Overview](#overview)
  - [Command Structure](#command-structure)
  - [Migration Map](#migration-map)
    - [Template Commands (v0.3.0)](#template-commands-v030)
    - [Documentation Commands](#documentation-commands)
    - [Quick Migration Examples](#quick-migration-examples)
    - [Discover Command Structure](#discover-command-structure)
  - [Command Reference](#command-reference)
    - [Documentation Commands](#documentation-commands)
    - [Organization & Repository Commands](#organization-repository-commands)
    - [Repository Template Commands (NEW in v0.3.0)](#repository-template-commands-new-in-v030)
    - [Utilities Commands](#utilities-commands)
    - [Configuration & Submodules](#configuration-submodules)
  - [Usage Examples](#usage-examples)
    - [GitHub Backend Status (NEW in v0.3.0)](#github-backend-status-new-in-v030)
    - [Template Management (NEW in v0.3.0)](#template-management-new-in-v030)
    - [Documentation Listing](#documentation-listing)
    - [Configuration & Submodules](#configuration-submodules)
  - [Usage Examples](#usage-examples)
    - [Agent Management](#agent-management)

## Overview

This document describes the CMR CLI command hierarchy for **v0.3.0+**. The CLI provides 8 top-level command groups for managing chimera-lab organizations, repositories, and documentation.

> **Breaking Change in v0.3.0**: `cmr template` commands moved to `cmr repo template` subgroup.

______________________________________________________________________

## Command Structure

**Current Structure (v0.3.0+):**

```
cmr
├── config          # Configuration management
├── docs            # Unified documentation (agents, knowledge, prompts, templates)
├── ls              # File listing by documentation status
├── org             # Organization repositories
├── repo            # Repository management
│   └── template    # Template management for current repo
├── submodules      # Submodule operations
├── utils           # System utilities (cache, graph)
└── wd              # Working directory navigation
```

______________________________________________________________________

## Migration Map

### Template Commands (v0.3.0)

| Old Command (v0.2.0) | New Command (v0.3.0) | Notes | |-------------|-------------|-------| | `cmr template list` | `cmr repo template list` | Now shows files from current repo's template | | `cmr template reset` | `cmr repo template reset` | Moved to repo subgroup | | `cmr template update` | `cmr repo template update` | Moved to repo subgroup | | N/A | `cmr repo template validate` | NEW: Validate template sync |

### Documentation Commands

| Old Command | New Command | Notes | |-------------|-------------|-------| | `cmr agents list` | `cmr docs agents list` | Moved under docs/ | | `cmr agents show` | `cmr docs agents show` | Moved under docs/ | | `cmr agents install` | `cmr docs agents install` | Moved under docs/ | | `cmr agents update` | `cmr docs agents update` | Moved under docs/ | | `cmr agents validate` | `cmr docs agents validate` | Moved under docs/ | | `cmr knowledge list` | `cmr docs knowledge list` | Moved under docs/ | | `cmr knowledge show` | `cmr docs knowledge show` | Moved under docs/ | | `cmr knowledge install` | `cmr docs knowledge install` | Moved under docs/ | | `cmr knowledge update` | `cmr docs knowledge update` | Moved under docs/ | | `cmr prompts list` | `cmr docs prompts list` | Moved under docs/ | | `cmr prompts show` | `cmr docs prompts show` | Moved under docs/ | | `cmr prompts install` | `cmr docs prompts install` | Moved under docs/ | | `cmr prompts update` | `cmr docs prompts update` | Moved under docs/ |

### Quick Migration Examples

```bash
# Organization
cmr org list --output tree  # (was: cmr graph repos)
cmr org tree                # (was: cmr graph tree)

# Templates - NOW UNDER REPO
cmr repo template list      # (was: cmr template list) - shows current repo's template files
cmr repo template reset     # (was: cmr template reset)
cmr repo template update    # (was: cmr template update)
cmr repo template validate  # NEW: validate template synchronization
```

### Discover Command Structure

```bash
cmr --help                  # See all 6 top-level groups
cmr docs --help             # See unified documentation commands
cmr utils --help            # See system utilities
cmr org --help              # See organization commands
cmr repo --help             # See repository commands
cmr repo template --help    # See template management for current repo
```

**Last Updated**: 2026-01-05\
**Applies to**: v0.3.0+

______________________________________________________________________

## Command Reference

### Documentation Commands

- `cmr docs list` - List all documentation files in repository
- `cmr docs check` - Validate documentation quality (use `--verbose` to see files being checked)
- `cmr docs fix` - Fix documentation issues (use `--verbose` to see files being processed)
- `cmr docs headers validate <file>` - Validate typed headers in markdown file (use `--show-valid` to see all headers)
- `cmr docs headers list-typed` - List all 31 typed headers from registry
- `cmr docs agents list` - List available and installed agents
- `cmr docs agents show <name>` - Show agent details
- `cmr docs agents install <name>` - Install agent from org defaults
- `cmr docs agents update` - Update installed agents
- `cmr docs agents validate` - Validate agent structure
- `cmr docs knowledge list` - List knowledge base documents
- `cmr docs knowledge show <name>` - Show knowledge document details
- `cmr docs knowledge install <name>` - Install knowledge document
- `cmr docs knowledge update` - Update knowledge documents
- `cmr docs prompts list` - List prompt templates
- `cmr docs prompts show <name>` - Show prompt details
- `cmr docs prompts install <name>` - Install prompt template
- `cmr docs prompts update` - Update prompt templates
- `cmr docs templates format` - Apply variable substitution
- `cmr docs templates preview` - Preview variable substitution
- `cmr docs templates validate` - Validate variables
- `cmr docs templates apply-rules` - Apply template rules

### Organization & Repository Commands

- `cmr org list` - List all repositories (table, json, tree, graphml)
- `cmr org topic` - Show topic repositories with hierarchy
- `cmr org tree` - Display repository hierarchy tree
- `cmr repo init` - Initialize chimera-lab structure in existing repository
- `cmr repo deinit` - Remove chimera-lab structure (removes all files by default, use --keep-metadata to preserve configuration)
- `cmr repo status` - Show repository status and chimera-lab configuration
- `cmr repo issues` - Manage GitHub issues
- `cmr repo milestones` - Manage milestones
- `cmr repo labels` - Manage labels

### Repository Template Commands (NEW in v0.3.0)

- `cmr repo template list` - List files in current repository's template (shows local and remote template info)
- `cmr repo template reset` - Reset documentation from template
- `cmr repo template update` - Apply template manifest to repository (includes submodule update and validation)
- `cmr repo template validate` - Validate template file synchronization (shows local and remote template info)

### Utilities Commands

Three-level utility commands for metrics and graphs:

**Cache Management:**
- `cmr utils cache stats` - Display cache statistics
- `cmr utils cache invalidate` - Invalidate all caches
- `cmr utils cache clear` - Clear specific cache entries

**Metric Commands** (Statistical counts and distributions):
- `cmr utils metric template count` - Basic template usage counts
- `cmr utils metric template distribution` - Template distribution statistics
- `cmr utils metric repo overview` - Repository overview metrics
- `cmr utils metric repo levels` - Distribution by hierarchy level
- `cmr utils metric repo templates` - Distribution by template type
- `cmr utils metric docs overview` - Documentation overview counts
- `cmr utils metric docs coverage` - Files by directory
- `cmr utils metric agents overview` - Agent file overview
- `cmr utils metric agents list` - List all agent files

**Graph Commands** (Visual graph generation):
- `cmr utils graph template relation` - Template→repository relationships
- `cmr utils graph repo hierarchy` - Repository parent-child hierarchy
- `cmr utils graph docs structure` - Documentation directory structure
- `cmr utils graph agents structure` - Agent file organization
- `cmr utils graph agents relation [agent]` - Agent/prompt/skill/knowledge/doc relationships (PlantUML, optional agent filter)

### Working Directory & Listing Commands

- `cmr wd [target]` - Navigate working directory
- `cmr wd org` - Show organization path
- `cmr wd repo` - Show repository path
- `cmr ls` - List files categorized by documentation status

### Configuration & Submodules

- `cmr config org *` - Manage organization configuration
- `cmr config repo *` - Manage repository configuration
- `cmr config github status` - Show GitHub CLI and backend status (NEW in v0.3.0)
- `cmr submodules *` - Manage git submodules

______________________________________________________________________

## Usage Examples

### GitHub Backend Status (NEW in v0.3.0)

```bash
# Check GitHub authentication and backend status
cmr config github status

# Detailed output with rate limits and auth info
cmr config github status --verbose

# Example output:
# GitHub Backend Status
#
# ✔️ gh CLI found: /usr/bin/gh
# ✔️ gh CLI authenticated
# :warning: CHIMERA_LAB_CLI_GITHUB_API not set
#
# Backend Selection:
#   CLI (auto-detected)
#
# Recommendations:
#   ✔️ All set! Using gh CLI backend

# Authenticate with gh CLI (recommended)
gh auth login

# Or set API token (legacy)
export CHIMERA_LAB_CLI_GITHUB_API=ghp_your_token

# Force specific backend
export CHIMERA_LAB_GITHUB_BACKEND=api  # or "cli"
```

### Template Management (NEW in v0.3.0)

```bash
# List files from current repository's template
cd my-repo
cmr repo template list

# Validate template synchronization
cmr repo template validate

# Reset documentation from template
cmr repo template reset --overwrite

# Apply template using repository configuration (no manifest.json needed)
cmr repo template update --var version=2.0.0 --no-dry-run

# Template configuration sources (no manifest.json required):
# 1. .chimera-lab/meta.json (template field + metadata)
# 2. .chimera-lab/settings.json (custom_variables)
# 3. cmr utils cache (cached template data)
# 4. Template submodule or organization fallbacks

# Both repo init and template update automatically maintain remote_template in meta.json
```

### Documentation Listing

```bash
# List all documentation files in current repository (table format)
cmr docs list

# List documentation files in specific repository
cmr docs list /path/to/repo

# Export documentation list as JSON
cmr docs list --format json

# Count documentation files
cmr docs list --format json | jq length
```

**Metrics Examples:**
```bash
# Show template count metrics
cmr utils metric template count

# Show template distribution
cmr utils metric template distribution --output json

# Show repository overview
cmr utils metric repo overview

# Show distribution by levels with details
cmr utils metric repo levels

# Show docs coverage by directory
cmr utils metric docs coverage
```

**Graph Examples:**
```bash
# Generate template relation graph (tree view)
cmr utils graph template relation --output tree

# Generate DOT format graph
cmr utils graph template relation --output dot > template.dot

# Generate PNG image
cmr utils graph template relation --output png --file template.png

# Show repository hierarchy
cmr utils graph repo hierarchy --output tree

# Generate docs structure graph
cmr utils graph docs structure --output svg --file docs.svg

# Generate agent/prompt/knowledge/doc relationships (PlantUML)
cmr utils graph agents relation > relationships.puml

# Filter by specific agent
cmr utils graph agents relation writer > writer-relationships.puml
cmr utils graph agents relation technical-writer -o docs/diagrams/technical-writer.puml
```

### Configuration & Submodules

- `cmr config org *` - Manage organization configuration
- `cmr config repo *` - Manage repository configuration
- `cmr config github status` - Show GitHub CLI and backend status (NEW in v0.3.0)
- `cmr config headers show` - Show typed header configuration (NEW in v0.4.0)
- `cmr config headers show --verbose` - Include all 31 typed headers (NEW in v0.4.0)
- `cmr submodules *` - Manage git submodules

______________________________________________________________________

## Usage Examples

### Agent Management
