# Quick Reference: Auto-Fix Commands

## :book: Table of Contents

- [Quick Reference: Auto-Fix Commands](#quick-reference-auto-fix-commands)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Command Overview](#clipboard-command-overview)
  - [What Gets Fixed](#what-gets-fixed)
    - [:pushpin: 1. Version Tags](#pushpin-1-version-tags)
    - [2. Emoji Headers (50+ keywords)](#2-emoji-headers-50-keywords)
    - [:book: 3. Table of Contents](#book-3-table-of-contents)
    - [4. Markdown Spacing](#4-markdown-spacing)
    - [5. Missing README](#5-missing-readme)
  - [:bulb: Examples](#bulb-examples)
    - [Example 1: Simple README](#example-1-simple-readme)
    - [Example 2: Check & Fix](#example-2-check-fix)
- [... add more](#add-more)
- [Your implementation](#your-implementation)
  - [Then call it in fix():](#then-call-it-in-fix)
- [Save and report](#save-and-report)
  - [:books: Check documentation without fixing](#books-check-documentation-without-fixing)
  - [Initialize repository (uses file filtering)](#initialize-repository-uses-file-filtering)
  - [List all files in repo (respects filters)](#list-all-files-in-repo-respects-filters)
  - [For More Information](#for-more-information)

## :book: Table of content

- [Table of content](#table-of-content)
- [Quick Reference: Auto-Fix Commands](#quick-reference-auto-fix-commands)
  - [:clipboard: Command Overview](#clipboard-command-overview)
  - [What Gets Fixed](#what-gets-fixed)
    - [:pushpin: 1. Version Tags](#pushpin-1-version-tags)
    - [2. Emoji Headers (50+ keywords)](#2-emoji-headers-50-keywords)
    - [:book: 3. Table of Contents](#book-3-table-of-contents)
    - [4. Markdown Spacing](#4-markdown-spacing)
    - [5. Missing README](#5-missing-readme)
  - [:bulb: Examples](#bulb-examples)
    - [Example 1: Simple README](#example-1-simple-readme)
    - [Example 2: Check & Fix](#example-2-check-fix)
    - [:pencil2: Q: Can I customize emoji mappings?](#pencil2-q-can-i-customize-emoji-mappings)
    - [Q: How do I add a new auto-fix?](#q-how-do-i-add-a-new-auto-fix)
  - [Integration Points](#integration-points)
  - [Best Practices](#best-practices)
  - [:bulb: Output Examples](#bulb-output-examples)
    - [Success Output](#success-output)
    - [Dry-Run Output](#dry-run-output)
  - [Related Commands](#related-commands)
  - [For More Information](#for-more-information)

## :clipboard: Command Overview

```bash
## Preview what will be fixed (no changes made)
cmr docs fix --dry-run

## Apply all fixes
cmr docs fix

## :file_folder: Fix specific directory
cmr docs fix /path/to/repo

## :file_folder: Preview specific directory
cmr docs fix /path/to/repo --dry-run
```

## What Gets Fixed

### :pushpin: 1. Version Tags

```markdown
## Title

<!--(version=0.1.0)-->

Content here...
```

- Adds automatically if missing
- Placed after H1 header
- Only one per file (deduplication)

### 2. Emoji Headers (50+ keywords)

```markdown
## :clipboard: Title
## 🚀 Usage
## :wrench: Configuration
```

**Common emojis:**

- 📥 Installation
- 🚀 Usage
- :gear: Setup
- ✨ Features
- 👥 Contributing
- :books: Documentation
- 🛠️ Development
- :test_tube: Testing
- :file_folder: Structure
- ✏️ Customization

### :book: 3. Table of Contents

- Auto-generated from headers
- Includes emojis
- Correct markdown links
- Proper indentation

### 4. Markdown Spacing

- 2 blank lines before H2
- 1 blank line before H3+
- Consistent formatting

### 5. Missing README

- Creates if not exists
- Includes standard template
- Ready for customization

## :bulb: Examples

### Example 1: Simple README

**Before:**

```markdown
## Test Repository

## :book: Table of content

## Introduction
Content...

## :wrench: Configuration  
More content...
```

**After:**

```markdown
## :clipboard: Test Repository

<!--(version=0.1.0)-->

## ℹ️ Introduction

Content...

## :wrench: Configuration

More content...
```

### Example 2: Check & Fix

```bash
## 1. Preview changes
$ cd my-repo
$ cmr docs fix --dry-run
[bold green]✓[/bold green] Would add version tag to README.md
[bold green]✓[/bold green] Would add emoji headers in CONTRIBUTING.md
[bold green]✓[/bold green] Would update markdown spacing/TOC in README.md

## 2. Apply if happy
$ cmr docs fix
[bold green]✓[/bold green] Added version tag to README.md
[bold green]✓[/bold green] Added emoji headers in CONTRIBUTING.md  
[bold green]✓[/bold green] Updated markdown spacing/TOC in README.md

## 3. Verify result
$ head -10 README.md
## :clipboard: My Repository
<!--(version=0.1.0)-->
## Emoji Mapping Reference

**By Category:**

| Category | Emoji | Keywords |
|----------|-------|----------|
| Installation | 📥 | installation, install |
| Usage | 🚀 | usage, getting started, deployment |
| Setup | :gear: | setup, settings, configuration |
| Features | ✨ | features |
| Development | 🛠️ | development, dev |
| Testing | :test_tube: | testing, tests |
| Docs | :books: | documentation, docs, references |
| Structure | :file_folder: | structure, directory |
| About | ℹ️ | about, overview |
| Contributing | 👥 | contributing, contributors |
| License | 📜 | license |
| And more... | ... | 40+ more keywords |

## :sparkles: Features

:check_mark: **Non-Destructive**
- Dry-run mode to preview
- Preserves original content
- Only formats and structures

:check_mark: **Smart Detection**
- Detects duplicate versions
- Avoids duplicate emojis
- Respects existing structure

:check_mark: **Repository-Aware**
- Respects .gitignore
- Excludes git submodules
- Respects repository boundaries

:check_mark: **Pragmatic**
- Easy to add new emojis
- Easy to add new fixes
- Well documented
- Production ready

## :mag: Troubleshooting

### Q: Nothing was fixed - why?
A: All fixes may already be applied, or files don't match patterns. Check with `--dry-run` first.

### Q: How do I undo changes?
A: Use git to revert:
```bash
git checkout HEAD -- README.md  # Revert one file
git checkout HEAD -- .          # Revert all files
```

### :pencil2: :pencil2: Q: Can I customize emoji mappings?

A: Yes! Edit `src/cmrlab/docs.py`, function `_add_all_emojis()`:

```python
emoji_map = {
    "my-keyword": ":dart:",
    # ... add more
}
```

### Q: How do I add a new auto-fix?

A: Create a new function in `docs.py`:

```python
@staticmethod
def _fix_something(content: str) -> str:
    """Fix something in markdown."""
    # Your implementation
    return fixed_content

## Then call it in fix():
fixed = self._fix_something(content)
if fixed != content:
    # Save and report
```

## Integration Points

The auto-fix system integrates with:

- `cmr repo init` - Uses file filtering
- `cmr docs check` - Uses file filtering
- `cmr docs fix` - Main auto-fix command

## Best Practices

1. **Always preview first:**

   ```bash
   cmr docs fix --dry-run
   ```

1. **Use git to track changes:**

   ```bash
   git diff                    # See what changed
   git add -A                  # Stage changes
   git commit -m "docs: auto-fix"
   ```

1. **Customize for your needs:**

   - Add/remove emoji keywords
   - Adjust version numbers
   - Extend with new fixes

1. **Run regularly:**

   - Keep documentation consistent
   - Catch missing versions early
   - Maintain professional appearance

## :bulb: Output Examples

### Success Output

```
✓ Added version tag to README.md
✓ Added emoji headers in CONTRIBUTING.md
✓ Updated markdown spacing/TOC in README.md
```

### Dry-Run Output

```
[bold yellow]Would generate[/bold yellow] README.md
[bold green]✓[/bold green] Would add emoji headers in README.md
[bold green]✓[/bold green] Would update markdown spacing/TOC in README.md
```

## Related Commands

```bash
## :books: Check documentation without fixing
cmr docs check

## Initialize repository (uses file filtering)
cmr repo init

## List all files in repo (respects filters)
cmr tree
```

## For More Information

See detailed documentation:

- `.github/docs/AUTO_FIX_CAPABILITIES.md` - Complete feature guide
- `.github/docs/FILE_FILTERING.md` - Filtering system architecture
- `src/cmrlab/docs.py` - Source code with inline comments
