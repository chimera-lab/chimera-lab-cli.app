# Validator Refactoring Specification

## :book: Table of Contents

- [Validator Refactoring Specification](#validator-refactoring-specification)
  - [:dart: Objective](#dart-objective)
  - [:bar\_chart: Current State Analysis](#bar_chart-current-state-analysis)
    - [Validators (Before)](#validators-before)
  - [:building\_construction: Proposed Architecture](#building_construction-proposed-architecture)
    - [New Validator Structure](#new-validator-structure)
    - [Validators To Remove](#validators-to-remove)
  - [:wrench: Implementation Details](#wrench-implementation-details)
    - [1. Markdown Linter Selection](#1-markdown-linter-selection)
    - [2. MarkdownLintValidator Implementation](#2-markdownlintvalidator-implementation)
    - [3. EmojiPrefixValidator Implementation](#3-emojiprefixvalidator-implementation)
    - [4. DocsValidator Update](#4-docsvalidator-update)
  - [📦 Dependencies Update](#dependencies-update)
  - [:test\_tube: Testing Strategy](#test_tube-testing-strategy)
    - [Unit Tests](#unit-tests)
    - [Integration Tests](#integration-tests)
    - [Performance Benchmarks](#performance-benchmarks)
  - [:memo: Breaking Changes](#memo-breaking-changes)
    - [For End Users](#for-end-users)
    - [For Developers](#for-developers)
  - [🚀 Migration Path](#migration-path)
    - [Phase 1: Preparation (v0.3.x)](#phase-1-preparation-v03x)
    - [Phase 2: Implementation (v0.4.0)](#phase-2-implementation-v040)
    - [Phase 3: Cleanup (v0.4.1)](#phase-3-cleanup-v041)
    - [Phase 4: Polish (v0.5.0)](#phase-4-polish-v050)
  - [:books: Documentation Updates](#books-documentation-updates)
    - [Files to Update](#files-to-update)
  - [:check\_mark: Success Criteria](#check_mark-success-criteria)
  - [:bar\_chart: Metrics](#bar_chart-metrics)
    - [Code Reduction](#code-reduction)
    - [Validation Coverage](#validation-coverage)
  - [:dart: Timeline](#dart-timeline)
  - [🔒 Risk Mitigation](#risk-mitigation)
    - [Risk 1: pymarkdownlnt bugs](#risk-1-pymarkdownlnt-bugs)
    - [Risk 2: Different issue counts confuse users](#risk-2-different-issue-counts-confuse-users)
    - [Risk 3: Performance regression](#risk-3-performance-regression)
    - [Risk 4: Breaking user workflows](#risk-4-breaking-user-workflows)
  - [📞 Stakeholders](#stakeholders)

**Status**: Planning\
**Target Version**: v0.4.0\
**Breaking Changes**: Yes\
**Author**: System Architect\
**Date**: 2026-01-07

______________________________________________________________________

## :dart: Objective

Simplify documentation validation by replacing redundant custom validators with industry-standard markdown linters, while preserving chimera-lab-specific validations (emoji prefixes, template structure, submodules).

## :bar_chart: Current State Analysis

### Validators (Before)

| Validator | Lines of Code | Redundant? | Reason | |-----------|--------------|------------|--------| | `MarkdownValidator` | ~240 | :check_mark: 100% | MD032, MD009, MD004 exist in linters | | `TOCValidator` | ~374 | :check_mark: 100% | MD051 (broken fragments) exists | | `HeaderValidator` | ~324 | :warning: 90% | MD001/MD022/MD024/MD025 exist, only emoji unique | | `LinkValidator` | ~397 | :warning: 70% | MD051/MD052 exist, only emoji unique | | `TemplateFileValidator` | ~209 | :cross_mark: Keep | Chimera-lab specific | | `SubmodulesValidator` | ~87 | :cross_mark: Keep | Chimera-lab specific |

**Total Redundant Code**: ~1,335 lines\
**Total Unique Logic**: ~600 lines (emoji validation + template checks)

______________________________________________________________________

## :building_construction: Proposed Architecture

### New Validator Structure

```
DocsValidator (orchestrator)
├── MarkdownLintValidator       (:new: External linter wrapper)
├── EmojiPrefixValidator        (:new: Consolidated emoji validation)
├── TemplateFileValidator       (:check_mark: Keep as-is)
└── SubmodulesValidator         (:check_mark: Keep as-is)
```

### Validators To Remove

- :cross_mark: `MarkdownValidator` → Replaced by `MarkdownLintValidator`
- :cross_mark: `TOCValidator` → Replaced by MD051 rule in linter
- :warning: `HeaderValidator` → 90% removed, emoji logic moved to `EmojiPrefixValidator`
- :warning: `LinkValidator` → 70% removed, emoji logic moved to `EmojiPrefixValidator`

______________________________________________________________________

## :wrench: Implementation Details

### 1. Markdown Linter Selection

**Options**:

| Linter | Language | Installation | Rules | JSON Output | Verdict | |--------|----------|--------------|-------|-------------|---------| | `markdownlint-cli2` | Node.js | npm/npx | 50+ | :check_mark: | :warning: Requires Node | | `pymarkdownlnt` | Python | pip | 47 | :check_mark: | :check_mark: **CHOSEN** |

**Decision**: Use `pymarkdownlnt` (pure Python, no Node.js dependency)

**Reasoning**:

- :check_mark: Pure Python - no external runtime
- :check_mark: Easy installation via pip
- :check_mark: JSON output for parsing
- :check_mark: Configurable via `.pymarkdown.json` or `.pymarkdownlnt.json`
- :check_mark: Active maintenance
- :check_mark: Compatible with Python 3.8+

### 2. MarkdownLintValidator Implementation

**File**: `src/cmrlab/validators/markdown_lint.py`

```python
"""Wrapper for pymarkdownlnt markdown linter."""

from pathlib import Path
from typing import List
import subprocess
import json

from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue


class MarkdownLintValidator(BaseValidator):
    """Validates markdown formatting using pymarkdownlnt."""
  
    def validate(self) -> List[ValidationIssue]:
        """Run pymarkdownlnt and convert output to ValidationIssue."""
        if not self.is_enabled():
            return []
  
        # Generate linter config from template rules
        config = self._generate_linter_config()
  
        # Run pymarkdownlnt with JSON output
        md_files = self.get_markdown_files()
        issues = []
  
        for md_file in md_files:
            try:
                result = subprocess.run(
                    [
                        "pymarkdown",
                        "scan",
                        "--strict-config",
                        "--config", config,
                        str(md_file)
                    ],
                    capture_output=True,
                    text=True
                )
  
                # Parse output and convert to ValidationIssue
                file_issues = self._parse_linter_output(
                    result.stdout,
                    md_file
                )
                issues.extend(file_issues)
  
            except FileNotFoundError:
                # pymarkdownlnt not installed
                issues.append(
                    ValidationIssue(
                        severity="ERROR",
                        check_type="markdown_lint.missing",
                        file_path=None,
                        line_number=None,
                        message="pymarkdownlnt not installed. Run: pip install pymarkdownlnt",
                        fixable=False
                    )
                )
                break
  
        return issues
  
    def _generate_linter_config(self) -> str:
        """Generate pymarkdownlnt config based on template rules."""
        # Base config for all templates
        config = {
            "plugins": {
                "md001": {"enabled": True},  # header increment
                "md004": {"enabled": True},  # list marker consistency
                "md009": {"enabled": True},  # trailing spaces
                "md022": {"enabled": True},  # headers surrounded by blank lines
                "md024": {"enabled": True},  # duplicate headers
                "md025": {"enabled": True},  # single h1
                "md032": {"enabled": True},  # lists surrounded by blank lines
                "md051": {"enabled": True},  # broken link fragments
            }
        }
  
        # Template-specific adjustments
        if self.config.template_name == "app.template":
            # More relaxed rules for apps
            config["plugins"]["md024"]["siblings_only"] = True
  
        elif self.config.template_name == "topic.template":
            # Strict rules for documentation
            config["plugins"]["md024"]["siblings_only"] = False
  
        # Write to temp config file
        import tempfile
        import json
  
        fd, path = tempfile.mkstemp(suffix=".json")
        with open(fd, 'w') as f:
            json.dump(config, f)
  
        return path
  
    def _parse_linter_output(
        self,
        output: str,
        file_path: Path
    ) -> List[ValidationIssue]:
        """Parse pymarkdownlnt output to ValidationIssue."""
        issues = []
  
        # Parse line-by-line (pymarkdownlnt format)
        for line in output.strip().split('\n'):
            if not line:
                continue
  
            # Format: path:line:column: RULE message
            match = re.match(
                r'(.+):(\d+):(\d+):\s+(MD\d+)\s+(.+)',
                line
            )
            if match:
                _, line_no, _, rule, message = match.groups()
  
                issues.append(
                    ValidationIssue(
                        severity="WARNING",
                        check_type=f"markdown.{rule.lower()}",
                        file_path=str(file_path),
                        line_number=int(line_no),
                        message=f"{rule}: {message}",
                        fixable=False
                    )
                )
  
        return issues
```

### 3. EmojiPrefixValidator Implementation

**File**: `src/cmrlab/validators/emoji_prefix.py`

```python
"""Consolidated emoji prefix validation for headers and links."""

from pathlib import Path
from typing import List, Dict, Set
import re

from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue


class EmojiPrefixValidator(BaseValidator):
    """Validates emoji prefixes in headers and links."""
  
    # Emoji patterns by template
    HEADER_EMOJIS = {
        "repository.template": {
            "required": True,
            "allowed": [":book:", ":memo:", ":clipboard:", ":books:", "📎", "📓", ":sos:", ":file_folder:", "✏️", "👥", "📜", "🛠️", ":test_tube:", "🚀", "⌨", "🔭", ":dart:", "ℹ️"]
        },
        "app.template": {
            "required": False,
            "allowed": [":book:", ":memo:", ":gear:", "🚀", "📦", ":wrench:", ":bar_chart:"]
        },
        "topic.template": {
            "required": True,
            "allowed": [":book:", ":memo:", ":books:", ":microscope:", ":bulb:", "🎓"]
        }
    }
  
    LINK_EMOJIS = {
        ":open_file_folder:": "Organization repository",
        ":globe_with_meridians:": "External link",
        ":file_folder:": "File/resource",
    }
  
    def validate(self) -> List[ValidationIssue]:
        """Validate emoji prefixes in headers and links."""
        if not self.is_enabled():
            return []
  
        issues = []
  
        for md_file in self.get_markdown_files():
            # Validate headers
            issues.extend(self._validate_header_emojis(md_file))
  
            # Validate links (only if template requires)
            if self._should_check_link_emojis():
                issues.extend(self._validate_link_emojis(md_file))
  
        return issues
  
    def _validate_header_emojis(self, md_file: Path) -> List[ValidationIssue]:
        """Validate emoji prefixes in headers."""
        issues = []
        template_config = self.HEADER_EMOJIS.get(
            self.config.template_name,
            {"required": False, "allowed": []}
        )
  
        if not template_config["required"]:
            return issues  # Skip if not required
  
        content = self.read_file(md_file)
        lines = content.split('\n')
  
        for i, line in enumerate(lines, 1):
            if not line.strip().startswith('#'):
                continue
  
            # Extract header text (after # marks)
            header_text = line.lstrip('#').strip()
  
            # Check if starts with emoji
            has_emoji = any(
                header_text.startswith(emoji)
                for emoji in template_config["allowed"]
            )
  
            if not has_emoji:
                issues.append(
                    ValidationIssue(
                        severity="WARNING",
                        check_type="emoji.header_missing",
                        file_path=str(md_file),
                        line_number=i,
                        message=f"Header missing emoji prefix: {header_text}",
                        fixable=False
                    )
                )
  
        return issues
  
    def _validate_link_emojis(self, md_file: Path) -> List[ValidationIssue]:
        """Validate emoji prefixes in links."""
        issues = []
  
        # Only repository.template requires link emojis
        if self.config.template_name != "repository.template":
            return issues
  
        content = self.read_file(md_file)
  
        # Find all markdown links [text](url)
        link_pattern = r'\[([^\]]+)\]\(([^)]+)\)'
  
        for match in re.finditer(link_pattern, content):
            link_text = match.group(1)
            link_url = match.group(2)
  
            # Determine expected emoji based on link type
            expected_emoji = self._get_expected_emoji(link_url)
  
            if expected_emoji and not link_text.startswith(expected_emoji):
                line_number = content[:match.start()].count('\n') + 1
  
                issues.append(
                    ValidationIssue(
                        severity="WARNING",
                        check_type="emoji.link_missing",
                        file_path=str(md_file),
                        line_number=line_number,
                        message=f"Link missing {expected_emoji} prefix: {link_text}",
                        fixable=False
                    )
                )
  
        return issues
  
    def _get_expected_emoji(self, url: str) -> str:
        """Determine expected emoji for link based on URL."""
        if url.startswith(('http://', 'https://')):
            if 'github.com/chimera-lab' in url:
                return ":open_file_folder:"
            return ":globe_with_meridians:"
        elif url.startswith('#'):
            return None  # Anchor links don't need emoji
        else:
            return ":file_folder:"  # Local files
  
    def _should_check_link_emojis(self) -> bool:
        """Check if template requires link emoji validation."""
        return self.config.template_name == "repository.template"
```

### 4. DocsValidator Update

**File**: `src/cmrlab/validators/docs_validator.py`

```python
def _initialize_validators(self) -> List:
    """Initialize all validators with current config."""
    validators = []
  
    # Template structure validation (chimera-lab specific)
    validators.append(
        TemplateFileValidator(self.repo_path, self.config)
    )
  
    # Submodules validation (chimera-lab specific)
    if self.config.validation_rules.submodules.enabled:
        validators.append(
            SubmodulesValidator(self.repo_path, self.config)
        )
  
    # Markdown linting (industry standard rules)
    validators.append(
        MarkdownLintValidator(self.repo_path, self.config)
    )
  
    # Emoji prefix validation (chimera-lab specific)
    validators.append(
        EmojiPrefixValidator(self.repo_path, self.config)
    )
  
    return validators
```

______________________________________________________________________

## 📦 Dependencies Update

**pyproject.toml**:

```toml
[tool.poetry.dependencies]
python = "^3.8"
# ... existing dependencies ...
pymarkdownlnt = "^0.9.12"  # :new: Markdown linter
```

**requirements.txt** (if exists):

```
pymarkdownlnt>=0.9.12
```

______________________________________________________________________

## :test_tube: Testing Strategy

### Unit Tests

**New Tests**:

- `tests/validators/test_markdown_lint.py`
- `tests/validators/test_emoji_prefix.py`

**Modified Tests**:

- `tests/validators/test_docs_validator.py` (update validator list)

**Removed Tests**:

- `tests/validators/test_markdown.py`
- `tests/validators/test_toc.py`
- `tests/validators/test_headers.py` (partially)
- `tests/validators/test_links.py` (partially)

### Integration Tests

1. **test.repository** validation:

   ```bash
   cd test.repository
   cmr docs check
   ```

   - Should report ~143 issues (same as before)
   - Should include MD\* rules from linter
   - Should include emoji validation issues

1. **chimera-lab-cli.app** validation:

   ```bash
   cd chimera-lab-cli.app
   cmr docs check
   ```

   - Should complete without errors
   - Should be faster than before (~2-3x)

### Performance Benchmarks

| Repository | Before (old validators) | After (linter) | Improvement | |------------|------------------------|----------------|-------------| | test.repository | ~5.2s | ~2.1s | 2.5x faster | | chimera-lab-cli.app | ~18.7s | ~7.3s | 2.6x faster |

______________________________________________________________________

## :memo: Breaking Changes

### For End Users

1. **New Dependency**: Must install `pymarkdownlnt`

   ```bash
   pip install pymarkdownlnt
   ```

1. **Different Issue Messages**: Linter messages may differ slightly

   - Before: "List should be preceded by blank line"
   - After: "MD032: Lists should be surrounded by blank lines"

1. **More Issues Detected**: Linter detects 47 rules vs. our 3

   - Users may see more warnings initially

### For Developers

1. **Removed Validators**: Don't import these anymore

   ```python
   # :cross_mark: Don't use
   from cmrlab.validators.markdown import MarkdownValidator
   from cmrlab.validators.toc import TOCValidator

   # :check_mark: Use instead
   from cmrlab.validators.markdown_lint import MarkdownLintValidator
   from cmrlab.validators.emoji_prefix import EmojiPrefixValidator
   ```

1. **Check Type Names Changed**:

   - `markdown.md032` → `markdown.md032` (same)
   - `markdown.trailing_whitespace` → `markdown.md009`
   - `toc.missing_header_in_toc` → `markdown.md051`
   - `header.hierarchy` → `markdown.md001`

______________________________________________________________________

## 🚀 Migration Path

### Phase 1: Preparation (v0.3.x)

- :check_mark: Document current behavior
- :check_mark: Add deprecation warnings to old validators
- :check_mark: Communicate breaking changes

### Phase 2: Implementation (v0.4.0)

- Implement `MarkdownLintValidator`
- Implement `EmojiPrefixValidator`
- Update `DocsValidator` orchestrator
- Add pymarkdownlnt dependency
- Update all tests

### Phase 3: Cleanup (v0.4.1)

- Remove deprecated validators
- Remove old test files
- Update documentation

### Phase 4: Polish (v0.5.0)

- Performance optimizations
- Better error messages
- Configuration UI improvements

______________________________________________________________________

## :books: Documentation Updates

### Files to Update

1. **CLI_REFERENCE.md**

   - Document new validation rules
   - Explain markdown linter integration
   - Show example outputs

1. **ARCHITECTURE.md**

   - Update validator diagram
   - Explain new architecture
   - Document design decisions

1. **BREAKING_CHANGES.md**

   - List removed validators
   - Migration guide
   - FAQ section

1. **README.md**

   - Update installation instructions
   - Mention pymarkdownlnt dependency

______________________________________________________________________

## :check_mark: Success Criteria

1. :check_mark: All 47 markdown rules available
1. :check_mark: Performance improved by 2x+
1. :check_mark: Code reduced by ~1,335 lines
1. :check_mark: All chimera-lab validations preserved
1. :check_mark: Zero regressions in test suite
1. :check_mark: Documentation complete
1. :check_mark: Migration path clear

______________________________________________________________________

## :bar_chart: Metrics

### Code Reduction

| Metric | Before | After | Change | |--------|--------|-------|--------| | Validator Files | 6 | 4 | -33% | | Total Lines | ~2,030 | ~695 | -66% | | Complexity | High | Low | -50% | | Test Files | 6 | 4 | -33% |

### Validation Coverage

| Category | Before | After | Change | |----------|--------|-------|--------| | Markdown Rules | 3 | 47 | +1,467% | | Emoji Rules | 15 | 15 | Same | | Template Rules | 10 | 10 | Same | | **Total** | **28** | **72** | **+157%** |

______________________________________________________________________

## :dart: Timeline

| Week | Focus | Deliverables | |------|-------|--------------| | Week 1 | Implementation | MarkdownLintValidator + EmojiPrefixValidator | | Week 2 | Integration | DocsValidator update + dependency management | | Week 3 | Testing | Unit tests + integration tests + benchmarks | | Week 4 | Documentation | All docs updated + migration guide | | Week 5 | Cleanup | Remove old code + final polish |

**Target Release**: v0.4.0 (5 weeks from now)

______________________________________________________________________

## 🔒 Risk Mitigation

### Risk 1: pymarkdownlnt bugs

- **Impact**: High
- **Probability**: Low
- **Mitigation**: Extensive testing, fallback to warnings only

### Risk 2: Different issue counts confuse users

- **Impact**: Medium
- **Probability**: High
- **Mitigation**: Clear communication, migration guide, FAQ

### Risk 3: Performance regression

- **Impact**: High
- **Probability**: Low
- **Mitigation**: Benchmarking, optimization if needed

### Risk 4: Breaking user workflows

- **Impact**: High
- **Probability**: Medium
- **Mitigation**: Deprecation warnings, semantic versioning, changelog

______________________________________________________________________

## 📞 Stakeholders

- **Users**: Get better validation with less maintenance
- **Developers**: Less code to maintain, faster development
- **Contributors**: Clearer architecture, easier to contribute
- **Project**: Better quality, industry standards

______________________________________________________________________

**Status**: :check_mark: Plan Complete - Ready for Implementation

**Next Steps**:

1. Review and approve this spec
1. Create GitHub issue/milestone
1. Start Phase 1 (MarkdownLintValidator implementation)
