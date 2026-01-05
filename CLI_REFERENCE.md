# CMR CLI Command Structure

## Overview

This document describes the CMR CLI command hierarchy for **v0.3.0+**. The CLI provides 6 top-level command groups for managing chimera-lab organizations, repositories, and documentation.

> **Breaking Change in v0.3.0**: `cmr template` commands moved to `cmr repo template` subgroup.

---

## Command Structure

**Current Structure (v0.3.0+):**
```
cmr
├── config          # Configuration management
├── docs            # Unified documentation (agents, knowledge, prompts, templates)
│   ├── agents      # Moved from top-level
│   ├── knowledge   # Moved from top-level
│   ├── prompts     # Moved from top-level
│   └── templates   # Template-based doc operations
├── org             # Organization repositories (expanded with tree)
├── repo            # Repository management
│   └── template    # NEW: Template management for current repo
│       ├── list    # List template files
│       ├── reset   # Reset docs from template
│       ├── update  # Apply template manifest
│       └── validate # Verify template sync
├── submodules      # Submodule operations
└── utils           # System utilities (cache, wd, graph)
    ├── cache       # Moved from top-level
    ├── graph       # Moved from top-level (only template command)
    └── wd          # Moved from top-level
```

---

## Migration Map

### Template Commands (v0.3.0)

| Old Command (v0.2.0) | New Command (v0.3.0) | Notes |
|-------------|-------------|-------|
| `cmr template list` | `cmr repo template list` | Now shows files from current repo's template |
| `cmr template reset` | `cmr repo template reset` | Moved to repo subgroup |
| `cmr template update` | `cmr repo template update` | Moved to repo subgroup |
| N/A | `cmr repo template validate` | NEW: Validate template sync |

### Documentation Commands

| Old Command | New Command | Notes |
|-------------|-------------|-------|
| `cmr agents list` | `cmr docs agents list` | Moved under docs/ |
| `cmr agents show` | `cmr docs agents show` | Moved under docs/ |
| `cmr agents install` | `cmr docs agents install` | Moved under docs/ |
| `cmr agents update` | `cmr docs agents update` | Moved under docs/ |
| `cmr agents validate` | `cmr docs agents validate` | Moved under docs/ |
| `cmr knowledge list` | `cmr docs knowledge list` | Moved under docs/ |
| `cmr knowledge show` | `cmr docs knowledge show` | Moved under docs/ |
| `cmr knowledge install` | `cmr docs knowledge install` | Moved under docs/ |
| `cmr knowledge update` | `cmr docs knowledge update` | Moved under docs/ |
| `cmr prompts list` | `cmr docs prompts list` | Moved under docs/ |
| `cmr prompts show` | `cmr docs prompts show` | Moved under docs/ |
| `cmr prompts install` | `cmr docs prompts install` | Moved under docs/ |
| `cmr prompts update` | `cmr docs prompts update` | Moved under docs/ |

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

**Last Updated**: 2026-01-05  
**Applies to**: v0.3.0+

---

## Command Reference

### Documentation Commands

- `cmr docs list` - List all documentation files in repository
- `cmr docs check` - Validate documentation quality (use `--verbose` to see files being checked)
- `cmr docs fix` - Fix documentation issues (use `--verbose` to see files being processed)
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

- `cmr utils cache stats` - Display cache statistics
- `cmr utils cache invalidate` - Invalidate all caches
- `cmr utils cache clear` - Clear specific cache entries
- `cmr utils wd [target]` - Navigate working directory
- `cmr utils wd org` - Show organization path
- `cmr utils wd repo` - Show repository path
- `cmr utils graph template` - Show template usage statistics

### Configuration & Submodules

- `cmr config *` - Manage configurations
- `cmr submodules *` - Manage git submodules

---

## Usage Examples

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
- `cmr utils graph template` - Show template usage statistics

### Configuration & Submodules

- `cmr config *` - Manage configurations
- `cmr submodules *` - Manage git submodules

---

## Usage Examples

### Agent Management
