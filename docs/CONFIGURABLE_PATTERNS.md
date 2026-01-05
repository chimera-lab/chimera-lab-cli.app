# Configurable File Patterns

## Overview

The chimera-lab CLI now supports configurable file patterns through `.chimera-lab/settings.json`. This allows you to customize which files are discovered and processed by different commands, without modifying the code.

## Default Patterns

When no custom patterns are configured, the CLI uses these defaults:

### Documentation Patterns (`doc_patterns`)
Used by: `cmr repo template list`, `cmr repo template update`, `cmr repo template reset`

```json
{
  "patterns": {
    "doc_patterns": [
      "*.md",
      "docs/*.md",
      "CHANGELOG.md",
      "README.md",
      "LICENSE",
      "CODE_OF_CONDUCT.md",
      "CONTRIBUTING.md",
      "SECURITY.md"
    ]
  }
}
```

### GitHub Patterns (`github_patterns`)
Used by: `cmr repo template *` commands when `--include-github` flag is used

```json
{
  "patterns": {
    "github_patterns": [
      ".github/*"
    ]
  }
}
```

### Agent Patterns (`agent_patterns`)
Used by: `cmr docs agents list`, `cmr docs agents install`, `cmr docs agents update`

```json
{
  "patterns": {
    "agent_patterns": [
      "*.agents.md"
    ]
  }
}
```

### Prompt Patterns (`prompt_patterns`)
Used by: `cmr docs prompts list`, `cmr docs prompts install`, `cmr docs prompts update`

```json
{
  "patterns": {
    "prompt_patterns": [
      "*.prompts.md"
    ]
  }
}
```

### Knowledge Patterns (`knowledge_patterns`)
Used by: `cmr docs knowledge list`, `cmr docs knowledge install`, `cmr docs knowledge update`

```json
{
  "patterns": {
    "knowledge_patterns": [
      "*.knowledge.md"
    ]
  }
}
```

### Docs Default Pattern (`docs_default_pattern`)
Used by: `cmr docs fix`, `cmr docs check` (when no `--pattern` specified)

```json
{
  "patterns": {
    "docs_default_pattern": "**/*.md"
  }
}
```

## Customizing Patterns

### 1. Add patterns to your `.chimera-lab/settings.json`

Create or edit `.chimera-lab/settings.json` in your repository:

```json
{
  "skip_files": [],
  "custom_variables": {},
  "patterns": {
    "doc_patterns": [
      "*.md",
      "*.txt",
      "documentation/*.md",
      "guides/**/*.md"
    ],
    "agent_patterns": [
      "*.md",
      "*.agent"
    ],
    "docs_default_pattern": "documentation/**/*.md"
  }
}
```

### 2. Only override what you need

You don't need to specify all patterns. The CLI will use defaults for any patterns you don't customize:

```json
{
  "patterns": {
    "agent_patterns": ["*.agent", "*.md"]
  }
}
```

In this example:
- `agent_patterns` will use your custom `["*.agent", "*.md"]`
- All other patterns (`doc_patterns`, `prompt_patterns`, etc.) will use their defaults

## Use Cases

### Include Additional File Types

Add `.txt` files to documentation discovery:

```json
{
  "patterns": {
    "doc_patterns": [
      "*.md",
      "*.txt",
      "docs/*.md",
      "docs/*.txt"
    ]
  }
}
```

### Change Documentation Directory

Use `documentation/` instead of `docs/`:

```json
{
  "patterns": {
    "doc_patterns": [
      "*.md",
      "documentation/*.md",
      "documentation/**/*.md",
      "README.md",
      "LICENSE"
    ],
    "docs_default_pattern": "documentation/**/*.md"
  }
}
```

### Custom Agent File Extension

Use `.agent` extension for agent files:

```json
{
  "patterns": {
    "agent_patterns": ["*.agent"]
  }
}
```

### Restrict to Specific Directories

Only process files in specific directories:

```json
{
  "patterns": {
    "doc_patterns": [
      "documentation/*.md",
      "guides/*.md"
    ],
    "docs_default_pattern": "documentation/*.md"
  }
}
```

## Pattern Syntax

Patterns use Python's `glob` syntax:

- `*.md` - All `.md` files in current directory
- `docs/*.md` - All `.md` files in `docs/` directory
- `**/*.md` - All `.md` files recursively
- `docs/**/*.md` - All `.md` files recursively under `docs/`
- `README.md` - Specific file

## Validation

Patterns must be:
- **Strings** (for single pattern like `docs_default_pattern`)
- **Arrays of strings** (for multiple patterns like `doc_patterns`)

Invalid patterns are silently ignored and defaults are used.

## Implementation Details

### Pattern Loading Priority

1. Load from `.chimera-lab/settings.json` if exists
2. Merge with defaults (custom patterns override defaults)
3. Validate pattern format
4. Fall back to defaults for invalid or missing patterns

### Module: `cmrlab.utils.patterns`

Key functions:
- `load_patterns_from_settings(repo_path)` - Load all patterns with defaults
- `get_doc_patterns(repo_path, include_github)` - Get doc patterns
- `get_agent_patterns(repo_path)` - Get agent patterns
- `get_prompt_patterns(repo_path)` - Get prompt patterns
- `get_knowledge_patterns(repo_path)` - Get knowledge patterns
- `get_docs_default_pattern(repo_path)` - Get default docs pattern

## Examples

### Organization-Level Defaults

Create `.chimera-lab/settings.json` at organization root to set defaults for all repositories:

```json
{
  "patterns": {
    "doc_patterns": [
      "*.md",
      "documentation/*.md",
      "README.md",
      "LICENSE"
    ]
  }
}
```

### Repository-Level Override

Each repository can override organization defaults in its own `.chimera-lab/settings.json`:

```json
{
  "patterns": {
    "doc_patterns": [
      "*.md",
      "*.rst",
      "docs/*.md"
    ]
  }
}
```

## Testing Custom Patterns

After configuring patterns, test with:

```bash
# Test doc pattern discovery
cmr repo template list

# Test docs command with custom default
cmr docs fix --dry-run

# Test agent pattern discovery
cmr docs agents list

# Test with specific pattern override
cmr docs fix --pattern "documentation/*.md"
```

## Troubleshooting

### Patterns not being applied

1. Check JSON syntax in `.chimera-lab/settings.json`
2. Ensure patterns are under `"patterns"` key
3. Verify pattern format (string or array of strings)
4. Test pattern matching with `ls` command

### No files found

1. Verify files exist in expected locations
2. Test glob pattern: `ls -1 <pattern>`
3. Check if pattern matches directory structure
4. Try with absolute path pattern

### Falls back to defaults

This happens when:
- `.chimera-lab/settings.json` doesn't exist
- JSON is invalid
- Pattern format is invalid (not string/array of strings)
- Pattern key is misspelled

The CLI will silently use defaults and continue working.

## See Also

- [patterns-design.md](../patterns-design.md) - Technical design document
- [src/cmrlab/utils/patterns.py](../src/cmrlab/utils/patterns.py) - Implementation
- [COPILOT_INSTRUCTIONS.md](../.github/copilot-instructions.md) - Development guidelines
