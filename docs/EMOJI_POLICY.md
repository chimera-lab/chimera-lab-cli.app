# :art: Emoji Policy - chimera-lab-cli

**Mandatory emoji shortcode usage across all chimera-lab documentation and code.**

## :book: Table of Contents

- [Overview](#telescope-overview)
- [Policy Rules](#wrench-policy-rules)
- [Typed Headers](#clipboard-typed-headers)
- [Code Examples](#toolbox-code-examples)
- [Validation](#mag-validation)
- [References](#books-references)

## :telescope: Overview

The chimera-lab system **enforces GitHub emoji shortcodes** (e.g., `:book:`, `:telescope:`) across all documentation and code. Native emoji characters (e.g., `📖`, `🔭`) are **not allowed** in markdown headers or code.

**Rationale**:
- **Platform-agnostic**: Shortcodes work consistently across all editors and terminals
- **Human-readable**: `:book:` is more readable than `📖` in source code
- **Git-friendly**: Shortcodes are plain ASCII, avoiding encoding issues
- **Searchable**: Easy to find and replace with text search tools

**Version**: Enforced in v0.4.0+ (TypedHeaderValidator)

## :wrench: Policy Rules

### :white_check_mark: Required Format

**H2 Headers in Markdown**:
```markdown
## :telescope: Overview
## :clipboard: Requirements
## :books: References
## :toolbox: Tools
```

**Code (Rich console output)**:
```python
from cmrlab.utils.console import console

# ✅ CORRECT: Use shortcodes
console.print("[bold green]:check_mark: Success[/bold green]")
console.print("[yellow]:warning: Warning[/yellow]")
console.print("[bold red]:cross_mark: Error[/bold red]")
```

### :x: Forbidden Format

**H2 Headers in Markdown**:
```markdown
## 🔭 Overview        # ❌ Native emoji
## 📋 Requirements    # ❌ Native emoji
## 📚 References      # ❌ Native emoji
```

**Code (Rich console output)**:
```python
# ❌ WRONG: Native emojis not allowed
console.print("[bold green]✓ Success[/bold green]")
console.print("[yellow]⚠️ Warning[/yellow]")
```

### Automatic Conversion

The `ConsoleWithEmojiSupport` class automatically converts shortcodes to native emojis **at display time**:

```python
from cmrlab.utils.console import console

# Input: shortcode
console.print(":check_mark: Done")

# Output: native emoji (terminal display only)
# ✅ Done
```

## :clipboard: Typed Headers

**31 Typed Headers** with mandatory shortcode prefixes (v0.4.0):

| Name | Shortcode | Emoji | Type |
|------|-----------|-------|------|
| **Fixed Headers (28)** | | | |
| Appendix | `:paperclip:` | 📎 | Fixed |
| Common Problems | `:hammer_and_wrench:` | 🛠️ | Fixed |
| Components | `:jigsaw:` | 🧩 | Fixed |
| Configuration | `:wrench:` | 🔧 | Fixed |
| Contributing | `:busts_in_silhouette:` | 👥 | Fixed |
| Credits | `:medal:` | 🏅 | Fixed |
| Customization | `:control_knobs:` | 🎛️ | Fixed |
| Files | `:page_facing_up:` | 📄 | Fixed |
| Installation | `:inbox_tray:` | 📥 | Fixed |
| Introduction | `:mega:` | 📢 | Fixed |
| License | `:scroll:` | 📜 | Fixed |
| Material | `:package:` | 📦 | Fixed |
| Notes | `:notebook:` | 📓 | Fixed |
| Overview | `:telescope:` | 🔭 | Fixed |
| References | `:books:` | 📚 | Fixed |
| Requirements | `:clipboard:` | 📋 | Fixed |
| Setup | `:building_construction:` | 🏗️ | Fixed |
| Structure | `:triangular_ruler:` | 📐 | Fixed |
| Technologies | `:triangular_ruler:` | 📐 | Fixed |
| Terminology | `:mag:` | 🔍 | Fixed |
| To-Do List | `:memo:` | 📝 | Fixed |
| Tools | `:toolbox:` | 🧰 | Fixed |
| Usage | `:keyboard:` | ⌨️ | Fixed |
| Warnings | `:warning:` | ⚠️ | Fixed |
| **Variable Headers (3)** | | | |
| Chapter | `:book:` | 📖 | Variable |
| Guide | `:world_map:` | 🗺️ | Variable |
| Step | `:compass:` | 🧭 | Variable |

**Variable Header Examples**:
```markdown
## :book: Chapter: Introduction
## :world_map: Guide: Setup
## :compass: Step: Configure Environment
```

## :toolbox: Code Examples

### Markdown Headers (Agents/Prompts)

```markdown
# project-manager.agent.md

## :book: Table Of Contents
## :wrench: Configuration
## :telescope: Overview
## :clipboard: Requirements
## :books: References
## :toolbox: Tools
## :warning: Warnings
## :memo: To-Do List
## :notebook: Notes
```

### Rich Console Output

```python
from cmrlab.utils.console import console
from rich.table import Table

# Success/Error messages
console.print("[bold green]:check_mark: Validation passed[/bold green]")
console.print("[bold red]:cross_mark: Validation failed[/bold red]")
console.print("[yellow]:warning: Warning: deprecated feature[/yellow]")

# Tables with emoji columns
table = Table(title="Status")
table.add_column("Status", style="cyan")
table.add_row(":check_mark: Completed")
table.add_row(":hourglass: In Progress")
table.add_row(":x: Failed")
console.print(table)
```

### Markdown Lists

```markdown
- :check_mark: Task completed
- :hourglass: Task in progress
- :x: Task failed
- :warning: Task blocked
```

## :mag: Validation

### TypedHeaderValidator (v0.4.0+)

Enforces shortcode usage in H2 headers:

```bash
# Validate headers with TypedHeaderValidator
cmr docs check file.md

# ✅ PASS: Uses shortcodes
## :telescope: Overview
## :clipboard: Requirements

# ❌ FAIL: Uses native emojis
## 🔭 Overview
## 📋 Requirements
```

**Configuration** (`.chimera-lab/settings.json`):

```json
{
  "validation": {
    "enabled_validators": [
      "TypedHeaderValidator",
      "EmojiFormat"
    ],
    "disabled_validators": [
      "header_emoji_rules"
    ],
    "headers": {
      "enforce_typed_headers": true,
      "require_emoji_prefix": true
    }
  }
}
```

### EmojiFormat Validator

Enforces shortcode format (not native emojis):

```bash
# Warns about native emojis in headers
cmr docs check file.md

# ❌ WARNING: Native emoji '📖' should use shortcode ':book:'
```

## :books: References

**Source Files**:
- [src/cmrlab/core/typed_headers.py](../src/cmrlab/core/typed_headers.py) - Typed headers registry with shortcode mappings
- [src/cmrlab/validators/typed_headers.py](../src/cmrlab/validators/typed_headers.py) - Shortcode enforcement
- [src/cmrlab/validators/emoji_format.py](../src/cmrlab/validators/emoji_format.py) - Native emoji detection
- [src/cmrlab/utils/console.py](../src/cmrlab/utils/console.py) - ConsoleWithEmojiSupport (shortcode→emoji conversion)

**Documentation**:
- [CLI_REFERENCE.md](../CLI_REFERENCE.md) - Command reference
- [.github/copilot-instructions.md](.github/copilot-instructions.md) - Development guidelines
- [ARCHITECTURE.md](../docs/ARCHITECTURE.md) - System architecture

**Related Issues**:
- v0.4.0: Typed header system implementation
- TypedHeaderValidator: Shortcode pattern recognition
- EmojiFormat validator: Native emoji prohibition

---

**Last Updated**: 2026-01-20  
**Version**: v0.4.0  
**Status**: ✅ Enforced
