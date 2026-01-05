# Changelog

## Table of content

- [Changelog](#changelog)
  - [Table of content](#table-of-content)
  - [:telescope: Overview](#telescope-overview)
  - [v0.3.0 (Unreleased)](#v030-unreleased)

## :telescope: Overview

## v0.3.0 (Unreleased)

### :boom: Breaking Changes

**Template Commands Moved to Repository Subgroup**

All `cmr template` commands have been moved to `cmr repo template` to better reflect that template operations are contextual to the current repository.

**Migration Guide:**

| Old Command (v0.2.0)      | New Command (v0.3.0)         |
|---------------------------|------------------------------|
| `cmr template list`       | `cmr repo template list`     |
| `cmr template reset`      | `cmr repo template reset`    |
| `cmr template update`     | `cmr repo template update`   |

**New Command:**
- `cmr repo template validate` - Validates that repository files are synchronized with the template

**Behavior Changes:**
- `cmr repo template list` now shows files from the **current repository's template** (from `.chimera-lab/meta.json`), not all templates in the organization
- All template commands now work in the context of the current repository
- Template discovery checks both `.chimera-lab/.template` and `.github/.template`

**Example:**
```bash
# Before (v0.2.0)
cmr template list          # Listed all org templates
cmr template reset         # Reset docs from template

# After (v0.3.0)
cmr repo template list     # Lists current repo's template files
cmr repo template reset    # Reset docs from current repo's template
cmr repo template validate # NEW: Check sync status
```

### :sparkles: New Features

- Added `cmr repo template` subgroup with 4 commands: `list`, `reset`, `update`, `validate`
  - Now uses `meta.json` fields: `template` (local name) and `remote_template` (remote URL)
  - Commands show both local template name and remote template URL when available
  - Better template discovery using local submodules and organization fallbacks
  - **`update` command now updates template submodules and runs post-update validation**
  - **Improved manifest discovery: searches `.chimera-lab/settings.json` and `.chimera-lab/.template/` first**
  - **Both `repo init` and `template update` automatically update `remote_template` field in meta.json**
  - **No longer requires manifest.json files - uses meta.json and settings.json configuration**
- Added `cmr docs list` command to display all documentation files in a repository
  - Supports table and JSON output formats
  - Shows file name, path, and size
  - Respects .gitignore rules and excludes common directories
- Added `cmr repo status` command to show comprehensive repository status
  - Shows git repository info, chimera-lab structure, template synchronization status
  - Displays documentation validation summary with error/warning counts
  - Lists missing template files and cache file status
  - Provides suggested actions based on repository state
  - Use --verbose for detailed breakdown of issues
- Added `cmr repo deinit` command to remove chimera-lab structure
  - Removes .chimera-lab/.template (file or submodule)
  - Removes all files by default (issues.json, milestones.json, labels.json, meta.json, settings.json)
  - Options: --keep-metadata (preserve meta.json/settings.json), --remove-structure (remove entire directory), --force
  - Useful for resetting configuration or switching templates
- Added `--verbose` flag to `cmr docs check` and `cmr docs fix` commands
  - Shows all markdown files being checked/processed before operation
  - Helps track progress on large repositories with many documentation files
  - Works with all options (--dry-run, --strict, --format, etc.)
- `cmr repo template validate` compares repository files against template and reports differences
- `cmr repo template list` shows files available in the repository's template
- `cmr docs` now shows help when run without subcommands (`no_args_is_help=True`)

### :wrench: Changes

- Reduced top-level command groups from 7 to 6 (template moved under repo)
- Template operations are now repository-contextual instead of organization-wide
- Updated [CLI_REFERENCE.md](CLI_REFERENCE.md) with v0.3.0 structure
- Updated `.github/copilot-instructions.md` to reflect new command hierarchy
