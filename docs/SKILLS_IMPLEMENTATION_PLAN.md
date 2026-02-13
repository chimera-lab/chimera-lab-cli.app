# :toolbox: Agent Skills Implementation Plan

## :telescope: Overview

Implementation plan for Agent Skills support in chimera-lab-cli following the [Agent Skills open standard](https://github.com/agentskills/agentskills) and [GitHub Copilot Agent Skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills).

**Purpose**: Enable specialized, reusable instructions and scripts that Copilot can automatically load when relevant to perform specific tasks.

**Key Differences from Agents/Prompts**:
- **Agents**: AI personalities with roles and responsibilities (`.agent.md` files)
- **Prompts**: Task-specific instructions that invoke agents (`.prompt.md` files)
- **Skills**: Task-specific, reusable instructions/scripts that Copilot auto-loads based on context (subdirectories with `SKILL.md`)

## :clipboard: Requirements

### Agent Skills Standard Specification

Per GitHub Copilot documentation:

1. **Directory Structure**: Each skill has its own subdirectory
   - Project skills: `.github/skills/<skill-name>/`
   - Personal skills: `~/.copilot/skills/<skill-name>/` (out of scope)
2. **Required File**: `SKILL.md` with YAML frontmatter
3. **Optional**: Scripts, examples, resources in skill directory
4. **Naming Convention**: Lowercase with hyphens for spaces

### Frontmatter Schema

Required fields:
- `name` (string): Unique identifier, lowercase, hyphens for spaces
- `description` (string): What the skill does and when Copilot should use it

Optional fields:
- `license` (string): License information

Example:
```yaml
---
name: github-actions-failure-debugging
description: Guide for debugging failing GitHub Actions workflows. Use this when asked to debug failing GitHub Actions workflows.
---
```

## :building_construction: Architecture Design

### Relationship Flow

**Complete Chain** (target architecture):
```
Prompt → Skills (1+) → Agent → Knowledge → Docs
  │         │           │         │          │
  │         │           │         │          └─ Markdown files (README, guides)
  │         │           │         └─ Domain knowledge (*.knowledge.md)
  │         │           └─ AI agent definitions (*.agent.md)
  │         └─ Task-specific instructions + scripts (SKILL.md + resources)
  └─ User request/task trigger (*.prompt.md)
```

**Phase 1 Implementation** (initial scope):
```
Prompt → Skills (1+) → Agent
```

**Current State** (without skills):
```
Prompt → Agent → Knowledge → Docs
```

**Key Change**: Skills introduce intermediary layer between prompts and agents, enabling:
- Reusable task-specific logic bundles
- Multiple skills per prompt
- Script/resource integration
- Context-aware auto-loading by Copilot

### 1. Directory Structure

```
.github/
├── agents/          # Existing: agent definitions
│   ├── cli-developer.agent.md
│   └── ...
├── prompts/         # Existing: prompt templates
│   ├── fix-docs.prompt.md
│   └── ...
└── skills/          # NEW: agent skills (subdirectories)
    ├── github-actions-debugging/
    │   ├── SKILL.md
    │   └── scripts/
    │       └── analyze-logs.py
    ├── api-testing/
    │   ├── SKILL.md
    │   └── examples/
    │       └── test-template.json
    └── documentation-generation/
        └── SKILL.md
```

**Key Difference**: Skills use subdirectories (for bundling scripts/resources) while agents/prompts use flat files.

### 2. Pydantic Models

Create `src/cmrlab/types/skills.py`:

```python
"""Agent skills management models.

Following the Agent Skills open standard:
https://github.com/agentskills/agentskills
"""

from __future__ import annotations
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set
from pydantic import BaseModel, ConfigDict, Field

class SkillFrontmatter(BaseModel):
    """YAML frontmatter for SKILL.md files."""
    
    model_config = ConfigDict(extra="ignore")
    
    # Required fields
    name: str = Field(
        description="Unique skill identifier (kebab-case)",
        min_length=1
    )
    description: str = Field(
        description="What the skill does and when to use it",
        min_length=1
    )
    
    # Optional fields
    license: Optional[str] = Field(
        default=None,
        description="License information"
    )
    tags: List[str] = Field(
        default_factory=list,
        description="Classification tags"
    )
    version: Optional[str] = Field(
        default=None,
        description="Skill version (semantic versioning)"
    )

class SkillStatus(str, Enum):
    """Installation status of skill."""
    AVAILABLE = "available"    # In org defaults, not in repo
    INSTALLED = "installed"    # Installed from org defaults
    CUSTOMIZED = "customized"  # Installed and modified
    LOCAL = "local"           # Created locally
    OUTDATED = "outdated"     # Newer version available

class SkillDocument(BaseModel):
    """Agent skill with instructions and optional resources."""
    
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    frontmatter: SkillFrontmatter
    instructions: str = Field(description="Markdown body with instructions")
    skill_dir: Path = Field(description="Path to skill directory")
    status: SkillStatus
    resources: List[Path] = Field(
        default_factory=list,
        description="Additional files (scripts, examples)"
    )
    
    @classmethod
    def from_directory(cls, skill_dir: Path) -> Optional['SkillDocument']:
        """Load skill from directory containing SKILL.md."""
        skill_file = skill_dir / "SKILL.md"
        if not skill_file.exists():
            return None
        
        from cmrlab.utils.frontmatter import FrontmatterParser
        
        content = skill_file.read_text()
        parse_result = FrontmatterParser.extract(content)
        
        if not parse_result or not parse_result.metadata:
            return None
        
        frontmatter = SkillFrontmatter.model_validate(parse_result.metadata)
        
        # Discover resources (all files except SKILL.md)
        resources = [
            f for f in skill_dir.rglob("*")
            if f.is_file() and f.name != "SKILL.md"
        ]
        
        return cls(
            frontmatter=frontmatter,
            instructions=parse_result.body.strip(),
            skill_dir=skill_dir,
            status=SkillStatus.LOCAL,
            resources=resources
        )
```

### 3. CLI Commands Structure

Follow existing `cmr docs` pattern with subcommands under `cmr docs skills`:

```python
# src/cmrlab/commands/skills.py

"""Agent skills management commands.

Commands for managing Agent Skills (open standard):
- cmr docs skills list - List available and installed skills
- cmr docs skills show - Show skill details
- cmr docs skills install - Install skill from org defaults
- cmr docs skills create - Create new skill directory structure
- cmr docs skills validate - Validate skill structure

Skills are stored in:
- Organization defaults: {org_root}/.chimera-lab/skills/<skill-name>/
- Repository: {repo}/.github/skills/<skill-name>/
"""

import typer
from pathlib import Path
from typing import Optional
from rich.table import Table
from cmrlab.utils.console import console
from cmrlab.core.path_resolver import PathResolver
from cmrlab.types.skills import SkillDocument

app = typer.Typer(help="Manage Agent Skills")

@app.command()
def list(
    org_only: bool = typer.Option(False, "--org-only", help="Show only org skills"),
    repo_only: bool = typer.Option(False, "--repo-only", help="Show only repo skills"),
):
    """List available and installed skills."""
    # Implementation similar to agents list
    pass

@app.command()
def show(
    skill_name: str = typer.Argument(..., help="Skill name"),
    resources: bool = typer.Option(False, "--resources", help="Show bundled resources"),
):
    """Show skill details and instructions."""
    pass

@app.command()
def create(
    skill_name: str = typer.Argument(..., help="Skill name (kebab-case)"),
    description: str = typer.Option(..., "--desc", help="Skill description"),
    with_scripts: bool = typer.Option(False, "--scripts", help="Create scripts/ subdir"),
):
    """Create new skill directory structure with SKILL.md template."""
    pass

@app.command()
def validate(
    skill_name: Optional[str] = typer.Argument(None, help="Validate specific skill"),
):
    """Validate skill structure and SKILL.md frontmatter."""
    pass

@app.command()
def install(
    skill_name: str = typer.Argument(..., help="Skill to install"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing"),
):
    """Install skill from org defaults to repository."""
    pass
```

Integration into `src/cmrlab/commands/docs.py`:

```python
# Add to docs.py
from cmrlab.commands.skills import app as skills_app

docs.add_typer(skills_app, name="skills")
```

### 4. Graph Integration

Update `src/cmrlab/commands/graph.py` to include skills in the relationship diagram:

**Phase 1 - Add Skills Components**:
```python
# Scan skills
skills_dir = repo_path / ".github" / "skills"
skill_files = []
if skills_dir.exists():
    for skill_dir in skills_dir.iterdir():
        if skill_dir.is_dir():
            skill_file = skill_dir / "SKILL.md"
            if skill_file.exists():
                try:
                    content = skill_file.read_text(encoding="utf-8")
                    parse_result = FrontmatterParser.extract(content)
                    
                    if parse_result and parse_result.metadata:
                        skill_name = parse_result.metadata.get("name", skill_dir.name)
                        skill_id = sanitize_id(skill_name)
                        puml.add_component(skill_id, skill_name, "skill")
                        skill_files.append((skill_file, parse_result))
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Failed to parse {skill_file}: {e}")
```

**Phase 2 - Add Relationships**:

Complete relationship chain:
- Prompt → Skills (prompts can invoke multiple skills)
- Skills → Agents (skills invoke specific agents)
- Agents → Knowledge (agents reference knowledge)
- Knowledge → Docs (knowledge references documentation)

Current implementation scope (Phase 1):
- Prompt → Skills (prompts specify which skills to use in frontmatter)
- Skills → Agents (skills reference agents in instructions body)

Future phases will add:
- Agents → Knowledge relationships (already working)
- Knowledge → Docs relationships (already working)

**PlantUML Styling**:
```python
# Add to plantuml_helper.py
"!define SKILL_COLOR #FFF9C4",  # Light amber for skills

package "Skills" {
  component "github-actions-debugging" as github_actions_debugging SKILL_COLOR
  component "api-testing" as api_testing SKILL_COLOR
}
```

### 5. Validation Logic

Create validator in `src/cmrlab/validators/skills_validator.py`:

```python
"""Skills structure and SKILL.md validation."""

from pathlib import Path
from typing import List
from cmrlab.validators.base import BaseValidator, ValidationIssue
from cmrlab.types.skills import SkillDocument

class SkillsValidator(BaseValidator):
    """Validates Agent Skills structure."""
    
    def validate(self) -> List[ValidationIssue]:
        issues = []
        
        skills_dir = self.repo_root / ".github" / "skills"
        if not skills_dir.exists():
            return issues
        
        for skill_dir in skills_dir.iterdir():
            if not skill_dir.is_dir():
                continue
            
            # Check SKILL.md exists
            skill_file = skill_dir / "SKILL.md"
            if not skill_file.exists():
                issues.append(ValidationIssue(
                    file_path=skill_dir,
                    line_number=0,
                    message=f"Missing SKILL.md in {skill_dir.name}",
                    severity="error"
                ))
                continue
            
            # Validate frontmatter
            skill = SkillDocument.from_directory(skill_dir)
            if not skill:
                issues.append(ValidationIssue(
                    file_path=skill_file,
                    line_number=0,
                    message="Invalid SKILL.md frontmatter",
                    severity="error"
                ))
                continue
            
            # Check name matches directory
            if skill.frontmatter.name != skill_dir.name:
                issues.append(ValidationIssue(
                    file_path=skill_file,
                    line_number=1,
                    message=f"Skill name '{skill.frontmatter.name}' doesn't match directory '{skill_dir.name}'",
                    severity="warning"
                ))
        
        return issues
```

### 6. Path Resolution

Update `src/cmrlab/core/path_resolver.py`:

```python
# Add helper methods
@staticmethod
def get_org_skills_dir() -> Optional[Path]:
    """Get organization skills directory."""
    return PathResolver.get_org_dir("skills")

@staticmethod
def get_repo_skills_dir(create: bool = False) -> Optional[Path]:
    """Get repository skills directory."""
    return PathResolver.get_repo_dir(".github/skills", create=create)
```

## :wrench: Implementation Tasks

### Phase 1: Core Models & Structure (2-3 hours)
1. Create `src/cmrlab/types/skills.py` with SkillFrontmatter, SkillDocument, SkillStatus
2. Add path resolution helpers to PathResolver
3. Create basic skills directory structure in test repositories
4. Write unit tests for skill loading

### Phase 2: CLI Commands (3-4 hours)
1. Create `src/cmrlab/commands/skills.py` with:
   - `list` - Show available/installed skills
   - `show` - Display skill details
   - `create` - Generate new skill structure
   - `validate` - Check skill validity
   - `install` - Copy from org defaults
2. Integrate into `cmr docs skills` namespace
3. Test all commands

### Phase 3: Validation (1-2 hours)
1. Create `src/cmrlab/validators/skills_validator.py`
2. Validate SKILL.md exists in each skill directory
3. Validate frontmatter (name, description required)
4. Check name matches directory name
5. Integrate into `cmr docs validate`

### Phase 4: Graph Integration (2-3 hours)
1. Update `src/cmrlab/commands/graph.py` relation() method:
   - Scan `.github/skills/*/SKILL.md` files
   - Add skill components to PlantUML
   - Extract relationships (skills → agents, skills → knowledge)
2. Update `src/cmrlab/utils/plantuml_helper.py`:
   - Add SKILL_COLOR definition
   - Add Skills package section
3. Test graph generation with skills

### Phase 5: Documentation & Examples (1-2 hours)
1. Create example skills in test repositories
2. Update copilot-instructions.md with skills information
3. Add skills section to CLI_REFERENCE.md
4. Update ARCHITECTURE.md with skills architecture

## :notebook: Example Skills

### Example 1: Documentation Generator

```
.github/skills/doc-generator/
├── SKILL.md
└── templates/
    ├── README.template.md
    └── API.template.md
```

**SKILL.md**:
```markdown
---
name: doc-generator
description: Generate standardized documentation using chimera-lab templates. Use when creating or updating README, API docs, or architectural documentation.
license: MIT
tags: [documentation, templates, automation]
---

## Documentation Generation Process

When asked to create or update documentation:

1. Identify documentation type (README, API, Architecture, etc.)
2. Use appropriate template from `templates/` directory
3. Apply chimera-lab header conventions (semantic headers with emojis)
4. Validate with `cmr docs validate`
5. Check links with `cmr docs check --links`

## Template Usage

Use templates as starting points:
- `README.template.md` - Repository README structure
- `API.template.md` - API documentation format

All templates follow typed headers system (see `cmr docs headers list-typed`).
```

### Example 2: GitHub Actions Debugger

```
.github/skills/gh-actions-debug/
├── SKILL.md
└── scripts/
    └── parse-workflow-logs.py
```

**SKILL.md**:
```markdown
---
name: gh-actions-debug
description: Debug failing GitHub Actions workflows. Use when investigating workflow failures or analyzing CI/CD issues.
tags: [github-actions, ci, debugging]
---

## Debugging Process

1. **Check Workflow Status**: Use `gh workflow list` to see recent runs
2. **Get Failure Logs**: Use `gh run view <run-id>` for detailed logs
3. **Parse Logs**: Run `scripts/parse-workflow-logs.py` to extract errors
4. **Analyze**: Look for common patterns:
   - Dependency version conflicts
   - Environment variable mismatches
   - Permission issues
5. **Fix and Test**: Update workflow file and test with `gh workflow run`

## Common Issues

- **Secrets not available**: Check if secret is defined in repo settings
- **Permission denied**: Ensure `permissions:` block includes required scopes
- **Checkout failed**: Verify `actions/checkout@v3` version and token
```

## :test_tube: Testing Strategy

1. **Unit Tests**:
   - SkillDocument loading from directory
   - Frontmatter validation
   - Resource discovery

2. **Integration Tests**:
   - Create skill with `cmr docs skills create`
   - List skills with org/repo filtering
   - Install from org defaults
   - Validate skill structure

3. **Graph Tests**:
   - Skills appear in relationship diagram
   - Relationships to agents/knowledge detected
   - PlantUML output contains Skills package

4. **Validator Tests**:
   - Missing SKILL.md detected
   - Invalid frontmatter reported
   - Name mismatch warnings

## :books: Related Standards & References

- [Agent Skills Open Standard](https://github.com/agentskills/agentskills)
- [GitHub Copilot Agent Skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills)
- [Anthropic Skills Repository](https://github.com/anthropics/skills)
- [Awesome Copilot Skills Collection](https://github.com/github/awesome-copilot)

## :warning: Compatibility Notes

**Differences from Agents/Prompts**:
1. **Structure**: Skills use subdirectories, agents/prompts use flat files
2. **File Name**: Skills require `SKILL.md`, agents use `*.agent.md`
3. **Resources**: Skills can bundle scripts/examples, agents cannot
4. **Discovery**: Skills scan directories, agents glob files
5. **Auto-loading**: Skills loaded by Copilot based on context, agents explicitly invoked
6. **Relationship Chain**: Prompts invoke Skills, Skills invoke Agents (instead of direct Prompt→Agent)

**Relationship Flow**:
- **Complete chain**: Prompt → Skills (multiple) → Agents → Knowledge → Docs
- **Phase 1 implementation**: Prompt → Skills (multiple) → Agents
- **Existing without skills**: Prompt → Agent → Knowledge → Docs (direct Prompt→Agent link)

Skills introduce an intermediary layer between prompts and agents, allowing:
- One prompt to use multiple skills
- Skills to encapsulate reusable task-specific logic
- Better separation between "what to do" (prompt) and "how to do it" (skill)

**Migration Considerations**:
- Existing agents/prompts remain unchanged
- Skills are additive, not replacement
- Some agent functionality might migrate to skills over time
- Graph visualization includes all three types

## :checkered_flag: Success Criteria

Implementation complete when:
- ✅ Skills can be created with `cmr docs skills create`
- ✅ Skills listed with `cmr docs skills list`
- ✅ Skills validation integrated into `cmr docs validate`
- ✅ Skills appear in `cmr utils graph agents relation` output
- ✅ Example skills documented and tested
- ✅ CLI documentation updated
- ✅ Tests passing for all skill operations
