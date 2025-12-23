# Commands Knowledge

Comprehensive reference for all chimera-lab-cli commands and their usage patterns.

## Command Structure

```
cmr [GROUP] [COMMAND] [OPTIONS] [ARGUMENTS]
```

All command groups support `--help` for detailed information.

## Command Groups

### `cwd` - Current Working Directory

Display organization and repository paths.

#### `cmr cwd org [PATH]`
Shows organization root path.
- Walks up directory tree looking for `.chimera-lab/` marker
- Falls back to `CHIMERA_LAB_CLI_ORG_PATH` environment variable

#### `cmr cwd repo [PATH]`
Shows repository root path.
- Identifies repository within organization structure

### `repo` - Repository Management

Manage repository issues, milestones, and labels.

#### `cmr repo issues`
Creates/syncs issues from `./.chimera-lab/issues.json`
- Requires: `IssueCollection` JSON format
- Fields: `title`, `id`, `milestone`, `estimate_hours`, `is_created`

#### `cmr repo milestones`
Creates/syncs milestones from JSON template.
- Sources: `${REPO_PATH}/.chimera-lab/milestones.json` or org-level

#### `cmr repo labels [TYPES...]`
Creates/syncs labels from JSON template.
- Accepts multiple label types as arguments

### `submodules` - Git Submodule Management

#### `cmr submodules update`
Updates all submodules recursively.
- Includes reverse updates for nested super-repositories

### `cd` - Directory Navigation

#### `cmr cd [REPOSITORY]`
Changes to specified repository directory.
- Searches organization recursively
- Repository need not be in current directory

### `docs` - Documentation Management

#### `cmr docs check`
Validates documentation consistency.
- Checks current repository documentation

#### `cmr docs fix`
Automatically fixes documentation issues.

### `templates` - Template Management

#### `cmr templates update`
Updates repository to latest template version.
- Applies template inheritance and migrations

### `rules` - Rule Enforcement

#### `cmr rules check`
Validates repository against organization rules.

#### `cmr rules fix`
Applies automatic fixes for rule compliance.

### `graph` - Visualization and Analytics

Generate GraphML and visualizations.

#### `cmr graph level`
Shows hierarchical level of repository/project.

#### `cmr graph all`
Complete graph of projects, repositories, templates.

#### `cmr graph network`
Network graph of project/template connections.

#### `cmr graph templates`
Template-repository relationships.

#### `cmr graph commits`
Commit history visualization.

#### `cmr graph tree`
Hierarchical tree of projects.

#### `cmr graph terms`
Term relationships between projects.

**Output Formats**:
- `--output json` → JSON data
- `--output table` → Rich table
- `--output text` → Plain text
- `--output graphml` → GraphML XML

### `tree` - Tree View

#### `cmr tree`
Displays repository/organization tree structure.

### `terms` - Terminology Management

#### `cmr terms search [TERM]`
Searches for specific term.

#### `cmr terms list`
Lists all defined terms.

#### `cmr terms link [TERM]`
Returns term documentation link.

### `workspace` - Workspace Management

#### `cmr workspace create [NAME]`
Creates new workspace configuration.
- Paths, environment variables, VSCode setup

#### `cmr workspace delete [NAME]`
Removes existing workspace.

#### `cmr workspace checkout [NAME]`
Activates workspace.
- Adjusts paths, environment, application/browser tabs

### `project` - Project Management

#### `cmr project issues`
Creates/syncs project-specific issues.

#### `cmr project docs`
Validates/fixes project documentation.

#### `cmr project plan`
Generates project planning.
- Based on milestones, templates, rules

### `org` - Organization Management

#### `cmr org list`
Lists all organizations under `CHIMERA_LAB_CLI_ORG_PATH`.

#### `cmr org topic`
Manages organization topics.

#### `cmr org terms`
Manages organization terms.

#### `cmr org guides`
Manages organization guides.

#### `cmr org projects`
Manages organization projects.

## Common Patterns

### JSON Configuration Files
All JSON configs use Pydantic validation:
```json
{
  "items": [
    { "title": "...", "id": 1, "milestone": "v1.0.0" }
  ]
}
```

### Path Resolution
1. Check current directory upward for `.chimera-lab/`
2. Fall back to `CHIMERA_LAB_CLI_ORG_PATH`
3. Use Walker class for recursive searches

### GitHub Integration
- Requires `gh` CLI installed and authenticated
- API token via `CHIMERA_LAB_CLI_GITHUB_API`

### Output Styling
- Uses Rich library for formatting
- Colors: `[red]`, `[green]`, `[yellow]`
- Tables, trees, progress bars supported
