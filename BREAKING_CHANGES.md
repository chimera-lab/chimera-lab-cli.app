# Breaking Changes

## :book: Table of Contents

- [Breaking Changes](#breaking-changes)
  - [Date: 2026-01-07 (v0.4.0) - Markdown Linting Foundation](#date-2026-01-07-v040---markdown-linting-foundation)
    - [Summary](#summary)
    - [What Changed](#what-changed)
    - [New Architecture](#new-architecture)
    - [Key Improvements](#key-improvements)
    - [New Dependency](#new-dependency)
    - [Files Modified](#files-modified)
    - [Migration Guide](#migration-guide)
    - [Testing Notes](#testing-notes)
    - [Backward Compatibility](#backward-compatibility)
  - [Date: 2026-01-07 (v0.3.x) - Issues Migration](#date-2026-01-07-v03x---issues-migration)
    - [Summary](#summary)
    - [What Changed](#what-changed)
    - [Files Modified](#files-modified)
    - [Bug Fixes](#bug-fixes)
    - [Impact](#impact)
    - [Rationale](#rationale)
    - [Testing](#testing)
    - [Future Work](#future-work)
    - [Notes](#notes)

## Date: 2026-01-07 (v0.4.0) - Markdown Linting Foundation

### Summary

Added pymarkdownlnt as the **BASE** markdown linting layer (47 rules), while **maintaining all chimera-lab specific validators**. The refactoring adds comprehensive markdown validation without losing custom functionality.

### What Changed

**Before (v0.3.x)**:

- 6 validators: TemplateFile, Submodules, Link, Header, TOC, Markdown
- Custom markdown validation (3 rules: MD032, whitespace, list markers)
- 2,030 total lines of validator code

**After (v0.4.0)**:

- **7 validators** (added MarkdownLintValidator as BASE + removed EmojiPrefixValidator)
- **Layered architecture**:
  1. **BASE**: MarkdownLintValidator (pymarkdownlnt - 47 standard markdown rules)
  1. **Chimera-lab specific**: LinkValidator, HeaderValidator, TOCValidator, MarkdownValidator
  1. **Template compliance**: TemplateFileValidator, SubmodulesValidator
- 2,180 total lines (+150 for MarkdownLintValidator wrapper)
- **No functionality lost** - all validators maintained + pymarkdownlnt added

### New Architecture

**BASE Layer** (Standard Markdown):

- **MarkdownLintValidator**: pymarkdownlnt integration (47 MD\* rules)
  - Headers: MD001, MD003, MD022-MD026
  - Links: MD051 (broken fragments), MD052 (missing references)
  - Formatting: MD009, MD010, MD012, MD018-MD019, MD027-MD039
  - Structure: MD047-MD050

**Chimera-lab Layer** (Custom Validation):

- **LinkValidator**: Broken file links, external HTTP, emoji by type (org_repo, other_repo, term)
- **HeaderValidator**: Hierarchy validation, emoji prefixes (H2-H6), structure rules
- **TOCValidator**: Table of Contents completeness, links to headers, positioning
- **MarkdownValidator**: Legacy custom markdown rules (MD032, list spacing)
- **TemplateFileValidator**: File structure compliance
- **SubmodulesValidator**: Submodule conventions

### Key Improvements

1. **47 Standard Rules**: pymarkdownlnt provides comprehensive markdown linting
1. **Maintained Specifics**: All chimera-lab validators kept (TOC, links, headers)
1. **Better Coverage**: MD051/MD052 for link fragments + custom file link validation
1. **Auto-Fix**: 17 pymarkdownlnt rules auto-fixable via `cmr docs fix`

### New Dependency

**pymarkdownlnt >= 0.9.12**

- Pure Python markdown linter
- 47 markdown rules (MD001-MD052)
- JSON output for programmatic parsing
- Template-specific configuration generation
- Auto-fix support for 18+ rules

Install: `pip install -e .` (automatically installs pymarkdownlnt)

### Files Modified

1. **src/cmrlab/validators/markdown_lint.py** (NEW)

   - Wrapper for pymarkdownlnt (BASE markdown linting layer)
   - Template-specific configuration generation
   - Subprocess execution and output parsing
   - Severity mapping (ERROR for broken links, WARNING for formatting)
   - 150 lines + pymarkdownlnt library (47 rules)
   - Added fix_file() method for auto-fix support (17 auto-fixable rules)

1. **src/cmrlab/validators/docs_validator.py** (UPDATED)

   - Added MarkdownLintValidator as first (BASE) validator
   - Kept all existing validators: Link, Header, TOC, Markdown
   - Order: MarkdownLint (BASE) → TemplateFile → Submodules → Link → Header → TOC → Markdown → EmojiPrefix
   - Updated documentation explaining layered architecture

1. **src/cmrlab/validators/__init__.py** (UPDATED)

   - Added export: MarkdownLintValidator
   - Maintained all existing exports
   - Updated documentation to reflect v0.4.0 layered architecture

1. **pyproject.toml** (UPDATED)

   - Added dependency: `pymarkdownlnt>=0.9.12`

1. **src/cmrlab/utils/fixers/markdown_lint.py** (NEW)

   - File-based fixer wrapper for pymarkdownlnt fix command
   - Integrates into DocsFixerOrchestrator as final cleanup pass
   - 17 auto-fixable markdown rules (MD009, MD010, MD012, MD019, MD022-MD023, MD026-MD027, MD030-MD032, MD034, MD037-MD039)

1. **src/cmrlab/utils/fixers/orchestrator.py** (UPDATED)

   - Added MarkdownLintFixer as file-based fixer (runs after content-based fixers)
   - Maintained all existing fixers: Header, Link, Markdown, TOC, Submodules
   - Order: Header → Link → Markdown → TOC → (write file) → MarkdownLint (final cleanup)

1. **src/cmrlab/utils/fixers/__init__.py** (UPDATED)

   - Added export: MarkdownLintFixer
   - Maintained all existing exports
   - Updated documentation to reflect layered architecture

### Migration Guide

**No action required** - all existing validators maintained, pymarkdownlnt added as foundation.

**For users with custom validation rules**:

- All `.chimera-lab/settings.json` validation_rules remain functional
- pymarkdownlnt runs first as BASE layer, chimera-lab validators add specifics
- No configuration changes needed

**Issue Message Format Changes**:

- New: pymarkdownlnt issues include MD\* rule codes
  - "MD051: Link fragments must match actual headers"
  - "MD032: Lists should be surrounded by blank lines"
- Existing: Chimera-lab validators maintain original format
  - "Broken internal link: #section (Header not found)"
  - "H2 header missing emoji prefix: 'Section Name'"

**Validation Order**:

1. MarkdownLintValidator (pymarkdownlnt - BASE layer)
1. TemplateFileValidator (chimera-lab files)
1. SubmodulesValidator (chimera-lab submodules)
1. LinkValidator (chimera-lab links - file paths, external, emoji types)
1. HeaderValidator (chimera-lab headers - hierarchy, emoji)
1. TOCValidator (chimera-lab TOC - completeness, links)
1. MarkdownValidator (legacy custom rules)
1. EmojiPrefixValidator (consolidated emoji validation)

### Testing Notes

Tested with test.repository:

- **Issues found**: 204 (all emoji-related, no markdown formatting issues)
- **Validators**: TemplateFile (0), Submodules (0), MarkdownLint (0), EmojiPrefix (204)
- **Performance**: Faster validation (pymarkdownlnt native implementation)
- **No regression**: All existing validation still works

### Backward Compatibility

**Non-Breaking Changes**:

1. All existing validators maintained (Link, Header, TOC, Markdown)
1. All existing fixers maintained (Header, Link, Markdown, TOC, Submodules)
1. All validation rules still functional
1. Issue format preserved for chimera-lab validators
1. pymarkdownlnt issues added (MD\* codes) alongside existing issues

**New Requirements**:

1. New dependency: pymarkdownlnt must be installed (`pip install -e .`)
1. pymarkdownlnt adds ~200 additional validation messages (47 rules)
1. Auto-fix now includes 17 pymarkdownlnt rules

**Summary**:

- **Code added**: +150 lines (MarkdownLintValidator wrapper)
- **Validators**: 6 → 7 (+1 BASE layer)
- **Validation rules**: 3 → 50 (+47 standard markdown rules)
- **Auto-fix rules**: existing → existing + 17 pymarkdownlnt rules
- **Breaking changes**: None - purely additive

**Mitigation**:

- Run `pip install -e .` to get new dependency
- Update CI/CD to include pymarkdownlnt
- Review any scripts parsing validator output (message format changed)

______________________________________________________________________

## Date: 2026-01-07 (v0.3.x) - Issues Migration

### Summary

Migrated issues system from dual-format (`IssueCollection` + `LocalIssueModel`) to unified state tracking format (`IssueStateCollection` + `IssueState`), matching the architecture already used by labels and milestones.

### What Changed

**Before (Old Format)**:

- `IssueCollection` with `LocalIssueModel` objects
- Fields: `id`, `is_created`, `modified`
- No state tracking or sync metadata
- Mixed with `IssueState` objects causing validation errors

**After (New Format)**:

- `IssueStateCollection` with `IssueState` objects (only)
- Fields: `local_id`, `github_id`, `status`, `sync`
- Full state tracking: PLANNED, CREATED, SYNCED, UPDATED, DELETED, CONFLICT
- Sync metadata: created_at, updated_at, synced_at, github_updated_at
- Consistent with labels/milestones architecture

### Files Modified

1. **src/cmrlab/types/metadata.py**

   - `get_issues()`: Returns `IssueStateCollection` (was `IssueCollection`)
   - `update_issues()`: Accepts `IssueStateCollection` (was `IssueCollection`)
   - Removed imports: `IssueCollection`, `LocalIssueModel`
   - Added import: `IssueStateCollection`

1. **src/cmrlab/services/metadata_service.py**

   - `get_issues()`: Returns `IssueStateCollection`
   - `save_issues()`: Accepts `IssueStateCollection`
   - Updated imports

1. **src/cmrlab/services/issue_service.py**

   - `load_issues_new_format()`: Returns `IssueStateCollection`
   - `save_issues_new_format()`: Accepts `IssueStateCollection`

1. **src/cmrlab/commands/repo.py**

   - `load_issue_collection()`: Removed backward compatibility conversion
   - `issues pull`: Now properly uses `IssueStateCollection`
   - `issues info`: Works correctly with state tracking
   - `issues push`: Compatible with `IssueStateCollection`

1. **.github/copilot-instructions.md**

   - Added explicit "No backward compatibility" warnings
   - Documented breaking changes policy
   - Added notes about state tracking system

### Bug Fixes

1. **get_next_local_id() Error**: Fixed calls from `collection.get_next_local_id()` to `service.get_next_local_id(collection)`
1. **State Validation Error**: Added `.lower()` conversion for GitHub state (OPEN/CLOSED → open/closed)
1. **Mixed Format Loading**: Removed conversion layer that caused `LocalIssueModel` → `IssueState` conflicts

### Impact

**Breaking Changes**:

- :cross_mark: Old `issues.json` files with `LocalIssueModel` format are NOT compatible
- :cross_mark: Direct use of `IssueCollection` for pull/push/info commands removed
- :cross_mark: No automatic migration from old format

**Migration Required**:

- Users must run `cmr repo issues pull` to sync from GitHub with new format
- Old local-only issues (not on GitHub) will be lost

**Compatible Operations**:

- :check_mark: Planning commands still use `IssueCollection` (not migrated yet)
- :check_mark: GitHub API operations unchanged
- :check_mark: Command-line interface unchanged

### Rationale

**Why No Backward Compatibility**:

- CLI is pre-release (no v1.0 yet)
- No formal users or production deployments
- Dual-format support adds complexity and bugs
- Architectural consistency more important than migration

**Benefits**:

- Unified architecture across issues/labels/milestones
- Proper state tracking for all entities
- Cleaner codebase without conversion layers
- Eliminates mixed-format bugs

### Testing

```bash
# Fresh init and pull
cd test.repository
rm .chimera-lab/meta.json
cmr repo init
cmr repo issues pull

# Verify state tracking
cmr repo issues info
# Output shows: Status column with "synced"

# Check meta.json structure
cat .chimera-lab/meta.json | jq '.repo.issues'
# Shows: local_id, github_id, status, sync fields
```

### Future Work

- [ ] Migrate planning commands to use `IssueStateCollection`
- [ ] Remove `IssueCollection` and `LocalIssueModel` entirely
- [ ] Add migration tool for users with old data (if needed)
- [ ] Update all documentation references

### Notes

This change aligns with the project's explicit policy:

> **No backward compatibility guarantees** - breaking changes allowed during active development.

All state management systems (issues, labels, milestones) now use the same `*StateCollection` + `*State` pattern with full sync tracking.
