______________________________________________________________________

## description: Execute the assigned task with proper planning before implementation

## :hammer_and_wrench: agent: cli-developer description: Execute CLI development tasks following chimera-lab-cli patterns and conventions.

# Work

## :book: Table of Contents

- [Work](#work)
  - [:book: Table of Contents](#book-table-of-contents)
  - [description: Execute the assigned task with proper planning before implementation](#description-execute-the-assigned-task-with-proper-planning-before-implementation)
  - [:hammer_and_wrench: agent: cli-developer description: Execute CLI development tasks following chimera-lab-cli patterns and conventions.](#hammerandwrench-agent-cli-developer-description-execute-cli-development-tasks-following-chimera-lab-cli-patterns-and-conventions)
  - [:book: Table of content](#book-table-of-content)
  - [:book: Table of content](#book-table-of-content)
  - [Pre-Work Context Gathering](#pre-work-context-gathering)
  - [Planning Phase](#planning-phase)
  - [:book: Implementation Guidelines](#book-implementation-guidelines)
    - [Adding New Commands](#adding-new-commands)
    - [Working with Walker](#working-with-walker)
    - [Using Pydantic Models](#using-pydantic-models)
    - [:electric_plug: GitHub API Integration](#electricplug-github-api-integration)
    - [Rich Output](#rich-output)
  - [Quality Checklist](#quality-checklist)
  - [:test_tube: Testing Workflow](#testtube-testing-workflow)
  - [:books: Documentation Updates](#books-documentation-updates)
  - [Completion Criteria](#completion-criteria)
  - [Common Pitfalls to Avoid](#common-pitfalls-to-avoid)

## :book: Table of content

- [Table of content](#table-of-content)
  - [description: Execute the assigned task with proper planning before implementation](#description-execute-the-assigned-task-with-proper-planning-before-implementation)
  - [agent: cli-developer
    description: Execute CLI development tasks following chimera-lab-cli patterns and conventions.](#agent-cli-developer-description-execute-cli-development-tasks-following-chimera-lab-cli-patterns-and-conventions)
- [Work](#work)
  - [:book: Table of content](#book-table-of-content)
  - [Pre-Work Context Gathering](#pre-work-context-gathering)
  - [Planning Phase](#planning-phase)
  - [:book: Implementation Guidelines](#book-implementation-guidelines)
    - [Adding New Commands](#adding-new-commands)
    - [Working with Walker](#working-with-walker)
    - [Using Pydantic Models](#using-pydantic-models)
    - [:electric_plug: GitHub API Integration](#electricplug-github-api-integration)
    - [Rich Output](#rich-output)
  - [Quality Checklist](#quality-checklist)
  - [:test_tube: Testing Workflow](#testtube-testing-workflow)
  - [:books: Documentation Updates](#books-documentation-updates)
  - [Completion Criteria](#completion-criteria)
  - [Common Pitfalls to Avoid](#common-pitfalls-to-avoid)

## :book: Table of content

- [description: Execute the assigned task with proper planning before implementation](#description-execute-the-assigned-task-with-proper-planning-before-implementation)
- [agent: cli-developer
  description: Execute CLI development tasks following chimera-lab-cli patterns and conventions.](#agent-cli-developer-description-execute-cli-development-tasks-following-chimera-lab-cli-patterns-and-conventions)
- [Table of content](#table-of-content)
- [Pre-Work Context Gathering](#pre-work-context-gathering)
- [Planning Phase](#planning-phase)
- [Implementation Guidelines](#implementation-guidelines)
  - [Adding New Commands](#adding-new-commands)
  - [Working with Walker](#working-with-walker)
  - [Using Pydantic Models](#using-pydantic-models)
  - [GitHub API Integration](#github-api-integration)
  - [Rich Output](#rich-output)
- [Quality Checklist](#quality-checklist)
- [Testing Workflow](#testing-workflow)
- [Documentation Updates](#documentation-updates)
- [Completion Criteria](#completion-criteria)
- [Common Pitfalls to Avoid](#common-pitfalls-to-avoid)

## Pre-Work Context Gathering

**FIRST: Understand the Task**

1. Read issue description completely (`gh issue view <number>`)
1. Identify affected components: command, module, type, documentation
1. Consult relevant knowledge base files
1. Review related code in `src/cmrlab/`

**SECOND: Gather Technical Context**

- **For new commands**: Review [commands.knowledge.md](../.github/knowledge/commands.knowledge.md) and [CLI_GUIDELINES.md](../.github/docs/CLI_GUIDELINES.md)
- **For repository operations**: Review [repository.knowledge.md](../.github/knowledge/repository.knowledge.md)
- **For automation features**: Review [automation.knowledge.md](../.github/knowledge/automation.knowledge.md)
- **For architecture decisions**: Review [ARCHITECTURE.md](../.github/docs/ARCHITECTURE.md)
- **For types/models**: Review existing Pydantic models in `src/cmrlab/types/`

## Planning Phase

**Create TODO List** with `manage_todo_list`:

```json
{
  "id": 1,
  "title": "Review existing implementation",
  "description": "Read relevant files in src/cmrlab/",
  "status": "not-started"
},
{
  "id": 2,
  "title": "Implement core functionality",
  "description": "Add/modify command or module",
  "status": "not-started"
},
{
  "id": 3,
  "title": "Add type hints and validation",
  "description": "Ensure Pydantic models and type hints complete",
  "status": "not-started"
},
{
  "id": 4,
  "title": "Update documentation",
  "description": "Update knowledge base, README, docstrings",
  "status": "not-started"
},
{
  "id": 5,
  "title": "Test manually",
  "description": "Run commands and verify output",
  "status": "not-started"
}
```

## :book: Implementation Guidelines

### Adding New Commands

**Structure** (Typer pattern):

```python
@app.command()
def command_name(
    arg: str = typer.Argument(..., help="Description"),
    option: bool = typer.Option(False, "--flag", help="Description")
):
    """Command description for --help text."""
    # Implementation
```

**Standards**:

- All commands must have docstrings
- Use Rich for formatted output (`console.print()`)
- Type hints on all parameters
- Error handling with clear messages
- Follow patterns from existing commands in `src/cmrlab/app.py`

### Working with Walker

**Path Resolution**:

```python
from cmrlab.walker import Walker

walker = Walker(start_path)
repos = walker.discover_repositories()  # Returns dict[str, Path]
```

**Common Patterns**:

- Always use Walker for path discovery
- Never hardcode organization paths
- Respect `.chimera-lab/` configuration
- Handle missing directories gracefully

### Using Pydantic Models

**Type Definitions** (`src/cmrlab/types/`):

- `IssueModel` - GitHub issues
- `MilestoneModel` - GitHub milestones
- `LabelModel` - GitHub labels
- `RepositoryModel` - Repository metadata

**Pattern**:

```python
from cmrlab.types.issues import IssueModel

issue = IssueModel.model_validate(issue_data)
```

### :electric_plug: GitHub API Integration

**Using requests**:

```python
import os
import requests

github_token = os.getenv("CHIMERA_LAB_CLI_GITHUB_API")
headers = {"Authorization": f"token {github_token}"}
response = requests.get(url, headers=headers)
```

**Best Practices**:

- Always check for `CHIMERA_LAB_CLI_GITHUB_API` environment variable
- Use Pydantic models to validate API responses
- Handle rate limiting and network errors
- Clear error messages when token missing

### Rich Output

**Console Formatting**:

```python
from rich.console import Console
from rich.table import Table

console = Console()
console.print("[bold green]Success:[/bold green] Operation completed")

table = Table(title="Results")
table.add_column("Name", style="cyan")
table.add_row("value")
console.print(table)
```

## Quality Checklist

**Before Marking Task Complete**:

- [ ] Code follows patterns from [CLI_GUIDELINES.md](../.github/docs/CLI_GUIDELINES.md)
- [ ] Type hints on all public functions
- [ ] Docstrings on all commands and functions
- [ ] Error handling with clear messages
- [ ] Rich formatting for output
- [ ] Manual testing completed (`cmr <command>`)
- [ ] Help text accurate (`cmr <command> --help`)
- [ ] Knowledge base updated if new patterns
- [ ] No hardcoded paths or credentials
- [ ] Pydantic models used for data validation

## :test_tube: Testing Workflow

**Manual Testing**:

```bash

## Activate virtual environment

source .venv/bin/activate

## :inbox_tray: Install in editable mode if needed

pip install -e .

## Test command

cmr <command> [args] [options]

## :sos: Verify help text

cmr <command> --help

## Test error cases

cmr <command> --invalid-option
```

**Common Test Scenarios**:

- Valid input → expected output
- Invalid input → clear error message
- Missing configuration → helpful guidance
- Missing GitHub token → clear instructions

## :books: Documentation Updates

**Required Updates**:

1. **Docstrings**: Command and function documentation
1. **Knowledge Base**: Update if new patterns introduced
1. **README**: Add usage examples for new commands
1. **CHANGELOG**: Document changes (coordinate with Project Manager)

**Knowledge Base Updates**:

- New commands → [commands.knowledge.md](../.github/knowledge/commands.knowledge.md)
- New patterns → [system.knowledge.md](../.github/knowledge/system.knowledge.md)
- Repository features → [repository.knowledge.md](../.github/knowledge/repository.knowledge.md)
- Automation features → [automation.knowledge.md](../.github/knowledge/automation.knowledge.md)

## Completion Criteria

✅ **Implementation**: Feature works as specified\
✅ **Standards**: Follows CLI_GUIDELINES patterns\
✅ **Types**: Complete type hints and Pydantic validation\
✅ **Documentation**: Docstrings, help text, knowledge base updated\
✅ **Testing**: Manual testing passed\
✅ **Integration**: Works with existing commands/modules\
✅ **Errors**: Clear error messages for edge cases

## Common Pitfalls to Avoid

❌ **DON'T**:

- Hardcode organization paths (use Walker)
- Forget type hints or docstrings
- Skip error handling
- Use plain print() (use Rich console)
- Ignore GitHub API rate limits
- Commit untested code

✅ **DO**:

- Use Walker for path discovery
- Add comprehensive type hints
- Handle errors gracefully with clear messages
- Format output with Rich
- Test manually before completing
- Follow existing code patterns

______________________________________________________________________

**Start by marking first TODO as in-progress, execute systematically, mark completed immediately after each step.**
