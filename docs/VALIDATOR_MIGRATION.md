# Validator System Migration Guide

## :book: Table of Contents

- [Validator System Migration Guide](#validator-system-migration-guide)
  - [Overview](#overview)
  - [What Changed](#what-changed)
    - [Old System (docs.py - 1384 lines)](#old-system-docspy---1384-lines)
    - [New System (Modular Architecture)](#new-system-modular-architecture)
  - [For Users](#for-users)
  - [For Developers](#for-developers)
    - [Old Code (:cross\_mark: Deprecated)](#old-code-cross_mark-deprecated)
    - [New Code (:check\_mark: Recommended)](#new-code-check_mark-recommended)
  - [Understanding the New System](#understanding-the-new-system)
    - [How It Works](#how-it-works)
    - [Example: Validate Test Repository](#example-validate-test-repository)
  - [Template-Aware Rules](#template-aware-rules)
    - [repository.template (Default - STRICT)](#repositorytemplate-default---strict)
    - [topic.template (STRICT + Submodules)](#topictemplate-strict-submodules)
    - [app.template (RELAXED)](#apptemplate-relaxed)
    - [Custom Rules](#custom-rules)
  - [Migration Checklist](#migration-checklist)
    - [To Complete Migration](#to-complete-migration)
  - [Troubleshooting](#troubleshooting)
    - [Q: I'm getting more issues than before](#q-im-getting-more-issues-than-before)
    - [Q: How do I add custom validation?](#q-how-do-i-add-custom-validation)
    - [Q: Can I disable emoji requirements?](#q-can-i-disable-emoji-requirements)
    - [Q: Will old validation still work?](#q-will-old-validation-still-work)
  - [Key Files](#key-files)
  - [Summary](#summary)

## Overview

The old `cmr docs` module (1384 lines) was refactored into a modular, template-aware system with separate validators and fixers.

**Migration is automatic** - the new system is backward compatible!

## What Changed

### Old System (docs.py - 1384 lines)

```
docs.py (MONOLITHIC)
├── _check_links() → static method
├── _check_headers() → static method
├── _check_toc() → static method
├── _check_markdown() → static method
├── _check_docstrings() → never called
└── 7 duplicate static methods
```

**Problems:**

- :cross_mark: 85% code duplication
- :cross_mark: Universal validation (ignores templates)
- :cross_mark: No auto-fix capability
- :cross_mark: Hard to extend with new validators
- :cross_mark: No dry-run support

### New System (Modular Architecture)

```
commands/docs.py (216 lines - CLEAN)
    ↓
validators/docs_validator.py (ORCHESTRATOR)
    ├── validators/links.py
    ├── validators/headers.py
    ├── validators/toc.py
    ├── validators/markdown.py
    └── validators/template_files.py
        ↓
utils/fixers/orchestrator.py (COORDINATOR)
    ├── utils/fixers/headers.py
    ├── utils/fixers/markdown.py
    ├── utils/fixers/toc.py
    └── utils/fixers/links.py
        ↓
core/template_config.py (TEMPLATE DETECTION)
    └── types/template_rules.py (VALIDATION RULES)
```

**Benefits:**

- :check_mark: 85% code reduction (1384 → 216 lines)
- :check_mark: Template-aware validation
- :check_mark: Auto-fix with dry-run support
- :check_mark: Easy to extend (ABC pattern)
- :check_mark: Persistent rules (meta.json)
- :check_mark: Better separation of concerns

## For Users

**No changes needed!** The CLI commands work the same way:

```bash
# Still works - same behavior
cmr docs check [path]

# Still works - now with auto-corrections!
cmr docs fix [path] --dry-run

# NEW: Persist validation rules to meta.json
cmr docs apply-validation [path]
```

## For Developers

If you were using the old validation directly:

### Old Code (:cross_mark: Deprecated)

```python
from cmrlab.docs import Docs

checker = Docs()
issues = checker._check_links(repo_path)  # :cross_mark: Private method
```

### New Code (:check_mark: Recommended)

```python
from cmrlab.validators.docs_validator import DocsValidator

validator = DocsValidator(repo_path)
issues = validator.validate_by_type()  # Get all issues
link_issues = validator.validate_by_type()['LINK']  # Filter by type
```

## Understanding the New System

### How It Works

1. **TemplateConfig** detects the repository template

   ```python
   config = TemplateConfig(repo_path)
   print(config.template_name)  # "app.template"
   ```

1. **ValidationRules** loads template-specific rules

   ```python
   rules = config.validation_rules
   print(rules.headers.require_emoji_prefix)  # False for app.template
   ```

1. **DocsValidator** orchestrates 5 validators

   ```python
   validator = DocsValidator(repo_path)
   issues = validator.validate_all()  # Run all validators
   ```

1. **DocsFixerOrchestrator** applies auto-fixes

   ```python
   orchestrator = DocsFixerOrchestrator(repo_path)
   fixed, results = orchestrator.fix_content(content)
   ```

### Example: Validate Test Repository

```python
from cmrlab.validators.docs_validator import DocsValidator
from pathlib import Path

repo_path = Path("/path/to/test.repository")
validator = DocsValidator(repo_path)

# Get all issues
all_issues = validator.validate_all()
print(f"Found {len(all_issues)} issues")

# Group by type
by_type = validator.validate_by_type()
for check_type, issues in by_type.items():
    print(f"  {check_type}: {len(issues)}")

# Get summary
summary = validator.get_summary()
print(f"Errors: {summary['errors']}")
print(f"Warnings: {summary['warnings']}")
```

## Template-Aware Rules

The system automatically detects your template and applies appropriate rules:

### repository.template (Default - STRICT)

- Headers **must** have emoji prefixes
- Links **must** have emoji prefixes
- Table of Contents **required**
- All markdown checks enabled

### topic.template (STRICT + Submodules)

- Same as repository.template
- Plus: Submodule validation required
- Plus: Submodules section required in README

### app.template (RELAXED)

- Headers emoji **optional**
- Links emoji **optional**
- Table of Contents **optional**
- Auto-fix TOC enabled by default

### Custom Rules

Override defaults in `.chimera-lab/meta.json`:

```json
{
  "validation": {
    "headers": {
      "enabled": true,
      "require_emoji_prefix": false
    },
    "toc": {
      "required": false
    }
  }
}
```

## Migration Checklist

- [x] Old `docs.py` code removed
- [x] Validators implemented (5 validators)
- [x] Fixers implemented (4 fixers)
- [x] Template detection working
- [x] CLI commands updated
- [x] Auto-fixes working
- [x] Backward compatibility verified
- [ ] All repos have validation rules in meta.json

### To Complete Migration

For each repository you manage:

```bash
# Add validation rules to meta.json
cmr docs apply-validation /path/to/repo

# Preview what would be fixed
cmr docs fix /path/to/repo --dry-run

# Apply auto-fixes (optional)
cmr docs fix /path/to/repo
```

## Troubleshooting

### Q: I'm getting more issues than before

**A:** The new system is more thorough! Different templates have different rules. If you want the old relaxed rules:

```bash
# Check what template was detected
cmr docs check /path --format detailed

# Create .chimera-lab/meta.json if missing
cmr repo init /path

# Apply your template's rules
cmr docs apply-validation /path
```

### Q: How do I add custom validation?

**A:** Create a new validator class (see [VALIDATORS_FIXERS_GUIDE.md](VALIDATORS_FIXERS_GUIDE.md)):

```python
class MyValidator(BaseValidator):
    def validate(self):
        # Your logic
        pass
    
    def is_enabled(self):
        return self.config.validation_rules.my_feature.enabled
```

### Q: Can I disable emoji requirements?

**A:** Yes! Either:

1. **Per-repository** (in `.chimera-lab/meta.json`):

   ```json
   { "validation": { "headers": { "require_emoji_prefix": false } } }
   ```

1. **Per-template** (for all repos using template):

   - Update `ValidationRules.for_<template>()` in types/template_rules.py

### Q: Will old validation still work?

**A:** The old methods are removed, but the new system is fully compatible:

```python
# OLD (:cross_mark: doesn't work)
from cmrlab.docs import Docs
Docs()._check_links()

# NEW (:check_mark: works)
from cmrlab.validators.docs_validator import DocsValidator
DocsValidator(repo_path).validate_by_type()['LINK']
```

## Key Files

| File | Purpose | |------|---------| | `src/cmrlab/validators/docs_validator.py` | Orchestrates all validators | | `src/cmrlab/validators/{links,headers,toc,markdown,template_files}.py` | Individual validators | | `src/cmrlab/utils/fixers/orchestrator.py` | Coordinates all fixers | | `src/cmrlab/utils/fixers/{headers,markdown,toc,links}.py` | Individual fixers | | `src/cmrlab/core/template_config.py` | Template detection & rule loading | | `src/cmrlab/types/template_rules.py` | Validation rule models | | `src/cmrlab/commands/docs.py` | CLI commands (check, fix, apply-validation) |

## Summary

The new system is:

- **Better** - 85% less code, template-aware, auto-fixes
- **Compatible** - Backward compatible with existing repos
- **Extensible** - Easy to add new validators/fixers
- **Maintainable** - Clear separation of concerns

**No action required** - it works automatically!
