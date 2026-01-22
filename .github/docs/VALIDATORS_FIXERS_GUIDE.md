## Template-Aware Validators & Fixers

### Overview

The refactored `cmr docs` module implements a template-aware validation and auto-fix system:

- **5 Validators** check different aspects of documentation
- **4 Fixers** automatically correct issues found
- **2 Orchestrators** coordinate validators and fixers
- **Template-aware rules** vary by template type (repository, topic, app)

### Validators

Each validator inherits from `BaseValidator` and implements a standard interface.

#### LinkValidator

**Location:** `src/cmrlab/validators/links.py`

Validates links in markdown files:

- Checks that links point to valid files or anchors
- Optionally requires emoji prefixes (e.g., `:globe_with_meridians: external`)
- Validates that relative links don't go outside repo

**Usage:**

```python
from cmrlab.validators.links import LinkValidator
validator = LinkValidator(repo_path, config)
issues = validator.validate()
```

#### HeaderValidator

**Location:** `src/cmrlab/validators/headers.py`

Validates markdown headers:

- Requires emoji prefixes on H2-H6 (configurable)
- Checks header hierarchy (no skipped levels)
- Detects duplicate headers
- Validates max depth

**Usage:**

```python
from cmrlab.validators.headers import HeaderValidator
validator = HeaderValidator(repo_path, config)
issues = validator.validate()
```

#### TOCValidator

**Location:** `src/cmrlab/validators/toc.py`

Validates Table of Contents:

- Checks TOC presence (if required)
- Validates TOC completeness (includes all headers)
- Verifies TOC links point to valid anchors
- Checks TOC position

**Usage:**

```python
from cmrlab.validators.toc import TOCValidator
validator = TOCValidator(repo_path, config)
issues = validator.validate()
```

#### MarkdownValidator

**Location:** `src/cmrlab/validators/markdown.py`

Validates markdown formatting:

- MD032: Check blank lines around lists
- Trailing whitespace on lines
- List marker consistency (\* → - → +)
- Line length (if configured)

**Usage:**

```python
from cmrlab.validators.markdown import MarkdownValidator
validator = MarkdownValidator(repo_path, config)
issues = validator.validate()
```

#### TemplateFileValidator

**Location:** `src/cmrlab/validators/template_files.py`

Validates repository structure:

- Checks for required files (README.md, CONTRIBUTING.md, etc)
- Validates .chimera-lab directory structure
- Verifies template consistency

**Usage:**

```python
from cmrlab.validators.template_files import TemplateFileValidator
validator = TemplateFileValidator(repo_path, config)
issues = validator.validate()
```

### Fixers

Each fixer inherits from `BaseFixer` and implements a standard interface.

#### HeaderFixer

**Location:** `src/cmrlab/utils/fixers/headers.py`

Automatically adds emoji prefixes to headers:

- H2: `:book:` (bookmark)
- H3: `:memo:` (memo)
- H4: `:gear:` (gear)
- H5: `:wrench:` (wrench)
- H6: `:small_red_triangle:` (small triangle)

**Usage:**

```python
from cmrlab.utils.fixers.headers import HeaderFixer
fixer = HeaderFixer(repo_path, config)
fixed_content, count = fixer.fix(content)
```

#### MarkdownFixer

**Location:** `src/cmrlab/utils/fixers/markdown.py`

Fixes markdown formatting issues:

- Adds blank lines around lists (MD032)
- Removes trailing whitespace
- Normalizes list markers (\* and + → -)
- Fixes indentation

**Usage:**

```python
from cmrlab.utils.fixers.markdown import MarkdownFixer
fixer = MarkdownFixer(repo_path, config)
fixed_content, count = fixer.fix(content)
```

#### TOCFixer

**Location:** `src/cmrlab/utils/fixers/toc.py`

Auto-generates Table of Contents:

- Extracts all H2+ headers
- Generates anchor links (#header-text-here)
- Places TOC after H1 header
- Updates or creates TOC section

**Usage:**

```python
from cmrlab.utils.fixers.toc import TOCFixer
fixer = TOCFixer(repo_path, config)
fixed_content, count = fixer.fix(content)
```

#### LinkFixer

**Location:** `src/cmrlab/utils/fixers/links.py`

Placeholder for future link correction (not yet implemented):

- Will normalize link formatting
- Will fix broken anchor references
- Will add emoji prefixes

### Orchestrators

#### DocsValidator

**Location:** `src/cmrlab/validators/docs_validator.py`

Orchestrates all 5 validators:

```python
from cmrlab.validators.docs_validator import DocsValidator

validator = DocsValidator(repo_path)
issues = validator.validate_all()           # Run all validators
by_type = validator.validate_by_type()      # Group by check type
by_file = validator.validate_by_file()      # Group by file
by_severity = validator.validate_by_severity()  # Group by severity
summary = validator.get_summary()            # Statistics
```

Methods:

- `validate_all()`: Returns all issues found
- `validate_by_type()`: Dict[check_type] → issues
- `validate_by_file()`: Dict[file_path] → issues
- `validate_by_severity()`: Dict[severity] → issues
- `get_summary()`: Returns statistics dict
- `has_errors()`: True if any ERROR severity
- `has_warnings()`: True if any WARNING severity

#### DocsFixerOrchestrator

**Location:** `src/cmrlab/utils/fixers/orchestrator.py`

Orchestrates all 4 fixers:

```python
from cmrlab.utils.fixers import DocsFixerOrchestrator

orchestrator = DocsFixerOrchestrator(repo_path)

# Fix content in memory
## :book: Table of Contents

- [Template-Aware Validators & Fixers](#template-aware-validators-fixers)
  - [Overview](#overview)
  - [Validators](#validators)
    - [LinkValidator](#linkvalidator)
    - [HeaderValidator](#headervalidator)
    - [TOCValidator](#tocvalidator)
    - [MarkdownValidator](#markdownvalidator)
    - [TemplateFileValidator](#templatefilevalidator)
  - [Fixers](#fixers)
    - [HeaderFixer](#headerfixer)
    - [MarkdownFixer](#markdownfixer)
    - [TOCFixer](#tocfixer)
    - [LinkFixer](#linkfixer)
  - [Orchestrators](#orchestrators)
    - [DocsValidator](#docsvalidator)
    - [DocsFixerOrchestrator](#docsfixerorchestrator)
  - [Template-Aware Validation Rules](#template-aware-validation-rules)
    - [repository.template (Strict)](#repositorytemplate-strict)
    - [topic.template (Strict + Submodules)](#topictemplate-strict-submodules)
    - [app.template (Relaxed)](#apptemplate-relaxed)
  - [Adding New Validators](#adding-new-validators)
  - [Adding New Fixers](#adding-new-fixers)
  - [Best Practices](#best-practices)
  - [Example: Custom Validator](#example-custom-validator)

fixed, results = orchestrator.fix_content(content)

# Fix file with optional dry-run
summary = orchestrator.fix_file(file_path, dry_run=False)

# Fix directory recursively
summaries = orchestrator.fix_directory(
    repo_path,
    pattern="**/*.md",
    dry_run=False,
    recursive=True
)

# Get overall statistics
stats = orchestrator.get_summary(summaries)
```

### Template-Aware Validation Rules

Different templates have different validation requirements:

#### repository.template (Strict)

```json
{
  "headers": {
    "require_emoji_prefix": true,
    "check_hierarchy": true
  },
  "links": {
    "require_emoji_prefix": true,
    "check_external": false
  },
  "toc": {
    "require_toc": true,
    "auto_generate": true
  },
  "markdown": {
    "check_list_spacing": true,
    "check_trailing_whitespace": true
  }
}
```

#### topic.template (Strict + Submodules)

Same as repository.template, plus:

```json
{
  "submodules": {
    "enabled": true,
    "require_submodules_section": true
  }
}
```

#### app.template (Relaxed)

```json
{
  "headers": {
    "require_emoji_prefix": false
  },
  "links": {
    "require_emoji_prefix": false
  },
  "toc": {
    "require_toc": false
  }
}
```

### Adding New Validators

1. **Create validator class** inheriting from `BaseValidator`:

```python
from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue

class MyValidator(BaseValidator):
    """Validates something specific."""
    
    def validate(self) -> List[ValidationIssue]:
        """Run validation checks."""
        issues = []
        
        if not self.is_enabled():
            return issues
        
        # Your validation logic here
        
        return issues
    
    def is_enabled(self) -> bool:
        """Check if this validator should run."""
        return self.config.validation_rules.my_feature.enabled
```

1. **Add to DocsValidator**:

```python
# In validators/docs_validator.py
from cmrlab.validators.my_validator import MyValidator

self.validators = [
    # ... existing validators ...
    MyValidator(self.repo_path, self.config),
]
```

1. **Add rules to ValidationRules**:

```python
# In types/template_rules.py
class MyFeatureRules(BaseModel):
    enabled: bool = True
    # ... other options ...

class ValidationRules(BaseModel):
    my_feature: MyFeatureRules = Field(default_factory=MyFeatureRules)
```

### Adding New Fixers

1. **Create fixer class** inheriting from `BaseFixer`:

```python
from cmrlab.utils.fixers.base import BaseFixer

class MyFixer(BaseFixer):
    """Fixes something specific."""
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Apply fixes and return (fixed_content, num_fixes)."""
        if not self.is_enabled():
            return content, 0
        
        # Your fixing logic here
        
        return fixed_content, fixes_count
    
    def is_enabled(self) -> bool:
        """Check if fixer should run."""
        return self.config.validation_rules.my_feature.enabled
```

1. **Add to DocsFixerOrchestrator**:

```python
# In utils/fixers/orchestrator.py
from cmrlab.utils.fixers.my_fixer import MyFixer

self.fixers: List[BaseFixer] = [
    # ... existing fixers ...
    MyFixer(repo_path, self.config),
]
```

### Best Practices

:check_mark: **DO:**

- Inherit from BaseValidator/BaseFixer for consistency
- Check `is_enabled()` before processing
- Use `ValidationIssue` model for consistency
- Respect template-specific rules
- Return clear, actionable messages
- Test with multiple templates

:cross_mark: **DON'T:**

- Hardcode validation rules
- Ignore template configuration
- Skip the is_enabled() check
- Create custom issue classes
- Modify files without dry-run support
- Assume all repos have .chimera-lab/meta.json

### Example: Custom Validator

```python
from pathlib import Path
from typing import List
from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue

class DocstringValidator(BaseValidator):
    """Check that all Python docstrings are present."""
    
    def validate(self) -> List[ValidationIssue]:
        issues = []
        
        if not self.is_enabled():
            return issues
        
        # Find all .py files
        py_files = self.repo_path.glob("**/*.py")
        
        for py_file in py_files:
            content = py_file.read_text()
            
            # Check for docstrings
            if not content.startswith('"""'):
                issues.append(ValidationIssue(
                    severity="WARNING",
                    check_type="docstring.missing_module",
                    file_path=str(py_file.relative_to(self.repo_path)),
                    line_number=1,
                    message="Module missing docstring"
                ))
        
        return issues
    
    def is_enabled(self) -> bool:
        # Add to ValidationRules first!
        return self.config.validation_rules.docstrings.enabled
```
