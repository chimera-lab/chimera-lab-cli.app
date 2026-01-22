# Document Type Rules Comparison

## Overview

This document compares validation rules and structure requirements across the three document types in chimera-lab-cli: Agents, Prompts, and Knowledge.

## Frontmatter Requirements

### Common Fields (All Types)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | ✅ Yes | Document identifier |
| `version` | string | ✅ Yes | Semantic version (e.g., "1.0.0") |
| `description` | string | ✅ Yes | Brief description |
| `category` | string | ❌ Optional | Document category |
| `tags` | array | ❌ Optional | Tags array |
| `author` | string | ❌ Optional | Author name |

### Type-Specific Fields

| Field | Agents | Prompts | Knowledge | Description |
|-------|--------|---------|-----------|-------------|
| `references` | ❌ | ❌ | ✅ Required | References array (must match content) |
| `variables` | ❌ | ⚠️ Optional | ❌ | Expected {{variables}} list |

## File Naming Patterns

### Configurable Patterns

All patterns are configurable via `.chimera-lab/settings.json`:

```json
{
  "agent_patterns": ["**/*.agent.md"],
  "prompt_patterns": ["**/*.prompt.md"],  
  "knowledge_patterns": ["**/*.knowledge.md"]
}
```

**Default Patterns**:
- **Agents**: `*.agent.md` (e.g., `cli-developer.agent.md`)
- **Prompts**: `*.prompt.md` (e.g., `commit.prompt.md`)
- **Knowledge**: `*.knowledge.md` (e.g., `system.knowledge.md`)

## Validation Rules

### Agents

**Required Sections** (from validation output):
- ❌ Role
- ❌ Main Goal
- ❌ Limitations
- ❌ Knowledge Base
- ❌ Operational Instructions
- ❌ Success Criteria

**Frontmatter Rules**:
- `name`, `version`, `description` are required
- `category`, `tags`, `author` are optional

**Content Rules**:
- Markdown structure validation
- Emoji shortcode usage (`:emoji_name:`)
- No specific section content requirements

### Prompts

**Required Sections** (from validation output):
- ❌ Purpose
- ❌ Input
- ❌ Output
- ❌ Examples

**Frontmatter Rules**:
- `name`, `version`, `description` are required
- `variables` field optional (lists expected {{variables}})

**Content Rules**:
- **Variable Extraction**: `{{variable}}` syntax detection
- Method: `prompt.extract_variables()` returns list of variables
- Variables in frontmatter should match content

**Example Variables**:
```markdown
Use {{model_name}} with {{temperature}} for {{task_description}}.
```
Extracts: `['model_name', 'temperature', 'task_description']`

### Knowledge

**Required Sections** (from validation output):
- ❌ Overview
- ❌ Key Concepts
- ❌ References (mandatory if references in frontmatter)

**Frontmatter Rules**:
- `name`, `version`, `description` are required
- `references` array is **required** (unique to knowledge docs)

**Content Rules**:
- **References Validation**: `validate_references()` function
- If `references` in frontmatter, **References section** is mandatory
- Each reference in frontmatter must appear in References section content
- Error if references missing or References section missing

**Example**:
```yaml
---
references:
  - "Architecture Document"
  - "API Reference"
---

## References

- [Architecture Document](./ARCHITECTURE.md)
- [API Reference](./API.md)
```

## Directory Structure

### Organization Level

```
{org_root}/.chimera-lab/
├── agents/          # Organization-wide agents
├── prompts/         # Organization-wide prompts
└── knowledge/       # Organization-wide knowledge
```

### Repository Level

```
{repo_root}/.github/
├── agents/          # Repository-specific agents
├── prompts/         # Repository-specific prompts
└── knowledge/       # Repository-specific knowledge
```

## Status Indicators

All document types use the same status logic:

| Status | Emoji | Description |
|--------|-------|-------------|
| `available` | 📥 | In org, not in repo |
| `installed` | ✅ | In both, repo version matches org |
| `outdated` | 🔄 | In both, repo version < org version |
| `customized` | ✏️ | In both, repo version > org version |
| `local` | 🏠 | In repo only, not in org |

## Helper Functions

### Agents
- None (uses base document methods)

### Prompts
```python
def extract_variables(self) -> List[str]:
    """Extract {{variable}} patterns from content."""
    import re
    return sorted(set(re.findall(r'{{([^}]+)}}', self.content)))
```

### Knowledge
```python
def validate_references(document: KnowledgeDocument) -> List[str]:
    """Validate references in frontmatter exist in content."""
    # Returns list of validation errors
    # - References section missing
    # - No references defined
    # - Reference X not found in References section
```

## Commands Comparison

### List Commands

All use same interface:
```bash
cmr docs agents list [--format json/table] [--verbose] [--org-only] [--repo-only]
cmr docs prompts list [--format json/table] [--verbose] [--org-only] [--repo-only]
cmr docs knowledge list [--format json/table] [--verbose] [--org-only] [--repo-only]
```

**JSON Output Schema** (identical for all):
```json
[{
  "name": "string",
  "org_version": "string|null",
  "repo_version": "string|null", 
  "status": "available|installed|outdated|customized|local",
  "description": "string"
}]
```

### Show Commands

```bash
cmr docs agents show <name> [--location repo/org/auto]
cmr docs prompts show <name> [--location repo/org/auto]
cmr docs knowledge show <name> [--location repo/org/auto]
```

**Output**:
- Frontmatter table
- File path
- Content preview
- Validation issues (type-specific)
- **Prompts**: Shows extracted variables
- **Knowledge**: Shows references count

### Install/Update Commands

All follow same pattern:
```bash
cmr docs {agents|prompts|knowledge} install <name> [--force] [--no-backup]
cmr docs {agents|prompts|knowledge} update [name] [--force]
```

## Implementation Notes

### PathResolver
Used by all types for path discovery:
```python
PathResolver.get_org_dir("agents|prompts|knowledge")
PathResolver.get_repo_dir(".github/agents|prompts|knowledge")
```

### DocumentManager
Generic manager used by all:
```python
DocumentManager(
    doc_type="agent|prompt|knowledge",
    org_subdir="agents|prompts|knowledge",
    repo_subdir=".github/agents|prompts|knowledge",
    loader=load_xxx_document,
    patterns_func=get_xxx_patterns,
    file_extension=".agent.md|.prompt.md|.knowledge.md"
)
```

### DocumentRenderer
Shared rendering:
```python
DocumentRenderer.render_list_table(org_docs, repo_docs, title, doc_type, format)
DocumentRenderer.render_document_details(document, title)
```

## Testing Checklist

- [x] All list commands return consistent JSON schema
- [x] All show commands handle proper file extensions
- [x] Error handling works for non-existent documents
- [x] Patterns configured correctly (*.agent.md, *.prompt.md, *.knowledge.md)
- [ ] Variables extraction works for prompts
- [ ] References validation works for knowledge
- [ ] Install/update commands work for all types
- [ ] Backup creation works correctly

## References

- [CLI_REFERENCE.md](../CLI_REFERENCE.md) - Command documentation
- [ARCHITECTURE.md](../docs/ARCHITECTURE.md) - System architecture
- [src/cmrlab/types/agents.py](../src/cmrlab/types/agents.py) - Document models
- [src/cmrlab/core/document_manager.py](../src/cmrlab/core/document_manager.py) - Generic manager
