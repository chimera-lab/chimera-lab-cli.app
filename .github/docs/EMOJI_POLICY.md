# Emoji Shortcode Policy

## :book: Table of Contents

- [Emoji Shortcode Policy](#emoji-shortcode-policy)
  - [Overview](#overview)
  - [Format](#format)
  - [How It Works](#how-it-works)
  - [Utility Functions](#utility-functions)
    - [`normalize\_shortcodes\_to\_emoji(text: str) -> str`](#normalize_shortcodes_to_emojitext-str---str)
    - [`normalize\_text\_to\_shortcodes(text: str) -> str`](#normalize_text_to_shortcodestext-str---str)
    - [`shortcode\_to\_emoji(shortcode: str) -> Optional[str]`](#shortcode_to_emojishortcode-str---optionalstr)
    - [`emoji\_to\_shortcode(emoji\_char: str) -> Optional[str]`](#emoji_to_shortcodeemoji_char-str---optionalstr)
  - [Common Emojis](#common-emojis)
  - [Best Practices](#best-practices)
    - [DO ✔️](#do)
    - [DON'T :cross\_mark:](#dont-cross_mark)
  - [Rich Markup Integration](#rich-markup-integration)
  - [Testing](#testing)
  - [Related Files](#related-files)
  - [References](#references)

## Overview

The chimera-lab-cli uses **emoji shortcodes** exclusively in source code to ensure:

1. **Consistency**: All emojis are in standardized shortcode format
1. **Maintainability**: Shortcodes are readable in plain text
1. **Portability**: Works across different terminals and encodings
1. **Conversion**: Automatic conversion to native emojis for display

## Format

All emojis in Python code **must** use shortcode format:

```python
# ✓ CORRECT: Use shortcodes
console.print("[bold green]:check_mark: Success[/bold green]")
table.add_row("Item", ":check_mark: created")

# ✗ WRONG: Native emoji characters
console.print("[bold green]✓ Success[/bold green]")
table.add_row("Item", ":check_mark: created")
```

## How It Works

The CLI uses the `emoji` library (already in dependencies) with a custom console wrapper:

1. **Write shortcodes**: Developers write `:check_mark:`, `:books:`, etc.
1. **Automatic conversion**: `ConsoleWithEmojiSupport` class converts to native emojis
1. **Display**: Rich console prints native emojis for terminal rendering

```python
from cmrlab.utils.console import console

# Input: shortcode
console.print(":check_mark: Done")

# Output: native emoji
# ✔️ Done
```

## Utility Functions

Located in `src/cmrlab/utils/emoji.py`:

### `normalize_shortcodes_to_emoji(text: str) -> str`

Converts emoji shortcodes to native characters:

```python
from cmrlab.utils.emoji import normalize_shortcodes_to_emoji

text = ":check_mark: Success"
result = normalize_shortcodes_to_emoji(text)
# Result: "✔️ Success"
```

### `normalize_text_to_shortcodes(text: str) -> str`

Converts native emojis to shortcodes (rarely needed):

```python
from cmrlab.utils.emoji import normalize_text_to_shortcodes

text = "✓ Success"
result = normalize_text_to_shortcodes(text)
# Result: ":check_mark: Success"
```

### `shortcode_to_emoji(shortcode: str) -> Optional[str]`

Converts a single shortcode:

```python
from cmrlab.utils.emoji import shortcode_to_emoji

emoji_char = shortcode_to_emoji(":books:")
# Result: ":books:"
```

### `emoji_to_shortcode(emoji_char: str) -> Optional[str]`

Converts a single emoji (rarely needed):

```python
from cmrlab.utils.emoji import emoji_to_shortcode

shortcode = emoji_to_shortcode("✓")
# Result: ":check_mark:"
```

## Common Emojis

| Shortcode | Emoji | Use Case | |-----------|-------|----------| | `:check_mark:` | ✔️ | Success, completed task | | `:cross_mark:` | :cross_mark: | Error, failed task | | `:books:` | :books: | Documentation, knowledge | | `:hammer_and_wrench:` | 🔨 | Development, building | | `:electric_plug:` | 🔌 | Integration, API | | `:test_tube:` | :test_tube: | Testing | | `:inbox_tray:` | 📥 | Installation, input | | `:warning:` | :warning: | Warning message | | `:information:` | ℹ️ | Info message | | `:gear:` | :gear: | Settings, configuration | | `:rocket:` | 🚀 | Launch, deployment |

## Best Practices

### DO ✔️

- Use shortcodes in all Python source files
- Reference shortcodes in documentation when discussing code
- Use `ConsoleWithEmojiSupport` (already the default `console` object)
- Test emoji rendering on different terminals

### DON'T :cross_mark:

- Insert native emoji characters in code
- Use HTML emoji codes (like `&#x2713;`)
- Assume terminal emoji rendering without testing
- Mix shortcode and native emoji formats

## Rich Markup Integration

Emoji shortcodes work seamlessly with Rich markup:

```python
# Color + emoji shortcode
console.print("[bold green]:check_mark: Success[/bold green]")

# Table with emojis
table.add_row("Status", ":check_mark: Completed")

# Progress with emojis  
console.print(":hourglass: Loading...")
```

## Testing

To verify shortcode rendering:

```bash
# Install CLI (if needed)
pip install -e .

# Run a command that uses emojis
cmr repo init --name test.repo --type project

# Verify output shows native emojis (✔️, :books:, etc.)
```

## Related Files

- **Utility Module**: `src/cmrlab/utils/emoji.py`
- **Console Wrapper**: `src/cmrlab/utils/console.py`
- **Dependencies**: `pyproject.toml` (includes `emoji>=2.0.0`)

## References

- [Emoji Library Documentation](https://github.com/carpedm20/emoji)
- [Common Emoji Shortcodes](https://unicode.org/emoji/charts/)
