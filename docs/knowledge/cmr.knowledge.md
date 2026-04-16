---
name: cmr
description: CMR CLI tool knowledge and usage patterns
---

# :file_folder: CMR CLI Knowledge

## :book: Table of Contents

- [:file_folder: CMR CLI Knowledge](./#file_folder-cmr-cli-knowledge)
  - [:telescope: Overview](./#telescope-overview)
  - [:triangular_ruler: Technologies](./#triangular_ruler-technologies)
  - [:building_construction: Structure](./#building_construction-structure)
    - [:building_construction: Command Groups](./#building_construction-command-groups)
    - [:building_construction: Commands & Subcommands](./#building_construction-commands-subcommands)
      - [:building_construction: cmr config](./#building_construction-cmr-config)
        - [:building_construction: cmr config show](./#building_construction-cmr-config-show)
        - [:building_construction: cmr config github](./#building_construction-cmr-config-github)
        - [:building_construction: cmr config rules](./#building_construction-cmr-config-rules)
        - [:building_construction: cmr config headers list](./#building_construction-cmr-config-headers-list)
        - [:building_construction: cmr config headers prompts](./#building_construction-cmr-config-headers-prompts)
        - [:building_construction: cmr config org](./#building_construction-cmr-config-org)
        - [:building_construction: cmr config repo](./#building_construction-cmr-config-repo)
      - [:building_construction: cmr meta](./#building_construction-cmr-meta)
        - [:building_construction: cmr meta show](./#building_construction-cmr-meta-show)
        - [:building_construction: cmr meta validate](./#building_construction-cmr-meta-validate)
        - [:building_construction: cmr meta infer](./#building_construction-cmr-meta-infer)
        - [:building_construction: cmr meta reset](./#building_construction-cmr-meta-reset)
        - [:building_construction: cmr meta expand](./#building_construction-cmr-meta-expand)
        - [:building_construction: cmr meta minimize](./#building_construction-cmr-meta-minimize)
      - [:building_construction: cmr docs](./#building_construction-cmr-docs)
        - [:building_construction: cmr docs list](./#building_construction-cmr-docs-list)
        - [:building_construction: cmr docs validate](./#building_construction-cmr-docs-validate)
        - [:building_construction: cmr docs fix](./#building_construction-cmr-docs-fix)
        - [:building_construction: cmr docs agents](./#building_construction-cmr-docs-agents)
        - [:building_construction: cmr docs knowledge](./#building_construction-cmr-docs-knowledge)
        - [:building_construction: cmr docs prompts](./#building_construction-cmr-docs-prompts)
        - [:building_construction: cmr docs render](./#building_construction-cmr-docs-render)
        - [:building_construction: cmr docs show](./#building_construction-cmr-docs-show)
        - [:building_construction: cmr docs templates](./#building_construction-cmr-docs-templates)
      - [:building_construction: cmr ls](./#building_construction-cmr-ls)
      - [:building_construction: cmr org](./#building_construction-cmr-org)
        - [:building_construction: cmr org list](./#building_construction-cmr-org-list)
        - [:building_construction: cmr org topic](./#building_construction-cmr-org-topic)
        - [:building_construction: cmr org tree](./#building_construction-cmr-org-tree)
        - [:building_construction: cmr org stats](./#building_construction-cmr-org-stats)
        - [:building_construction: cmr org export](./#building_construction-cmr-org-export)
      - [:building_construction: cmr repo](./#building_construction-cmr-repo)
        - [:building_construction: cmr repo init](./#building_construction-cmr-repo-init)
        - [:building_construction: cmr repo deinit](./#building_construction-cmr-repo-deinit)
        - [:building_construction: cmr repo status](./#building_construction-cmr-repo-status)
        - [:building_construction: cmr repo issues](./#building_construction-cmr-repo-issues)
        - [:building_construction: cmr repo milestones](./#building_construction-cmr-repo-milestones)
        - [:building_construction: cmr repo labels](./#building_construction-cmr-repo-labels)
        - [:building_construction: cmr repo template](./#building_construction-cmr-repo-template)
        - [:building_construction: cmr repo template list](./#building_construction-cmr-repo-template-list)
        - [:building_construction: cmr repo template show](./#building_construction-cmr-repo-template-show)
        - [:building_construction: cmr repo template install](./#building_construction-cmr-repo-template-install)
        - [:building_construction: cmr repo template uninstall](./#building_construction-cmr-repo-template-uninstall)
        - [:building_construction: cmr repo template detect](./#building_construction-cmr-repo-template-detect)
        - [:building_construction: cmr repo template diff](./#building_construction-cmr-repo-template-diff)
        - [:building_construction: cmr repo template update](./#building_construction-cmr-repo-template-update)
        - [:building_construction: cmr repo template reset](./#building_construction-cmr-repo-template-reset)
      - [:building_construction: cmr submodules](./#building_construction-cmr-submodules)
      - [:building_construction: cmr utils](./#building_construction-cmr-utils)
        - [:building_construction: cmr utils cache](./#building_construction-cmr-utils-cache)
        - [:building_construction: cmr utils graph template](./#building_construction-cmr-utils-graph-template)
      - [:building_construction: cmr wd](./#building_construction-cmr-wd)
        - [:building_construction: cmr wd org](./#building_construction-cmr-wd-org)
        - [:building_construction: cmr wd repo](./#building_construction-cmr-wd-repo)
      - [:building_construction: cmr project](./#building_construction-cmr-project)
        - [:building_construction: cmr project list](./#building_construction-cmr-project-list)
        - [:building_construction: cmr project show](./#building_construction-cmr-project-show)
        - [:building_construction: cmr project tree](./#building_construction-cmr-project-tree)
  - [:world_map: Guides](./#world_map-guides)
    - [:compass: Step: Discover repositories](./#compass-step-discover-repositories)
    - [:compass: Step: Manage documentation](./#compass-step-manage-documentation)
    - [:compass: Step: Manage configuration and metadata](./#compass-step-manage-configuration-and-metadata)
      - [:compass: Header prompts — `llm.headerPrompts`](./#compass-header-prompts-llmheaderprompts)
      - [:compass: Display colors — `display.colors`](./#compass-display-colors-displaycolors)
    - [:compass: Step: Manage templates](./#compass-step-manage-templates)
    - [:compass: Step: Render a template document](./#compass-step-render-a-template-document)
      - [:compass: Rendering pipeline](./#compass-rendering-pipeline)
      - [:compass: Template variables — `{{key}}`](./#compass-template-variables-key)
      - [:compass: i18n directives — `<!-- i18n<locale.file.key> -->`](./#compass-i18n-directives-i18nlocalefilekey)
      - [:compass: Fragment directives — `<!-- fragment<source#anchor> -->`](./#compass-fragment-directives-fragmentsourceanchor)
      - [:compass: LLM directives — `<!-- llm<prompt> -->`](./#compass-llm-directives-llmprompt)
      - [:compass: Tag directives — `<!-- llm<tags:name> -->`](./#compass-tag-directives-llmtagsname)
      - [:compass: Render commands](./#compass-render-commands)
      - [:compass: Validation and fixing](./#compass-validation-and-fixing)
    - [:compass: Step: Use CMR directives](./#compass-step-use-cmr-directives)
    - [:compass: Step: GitHub resources](./#compass-step-github-resources)
  - [:hammer_and_wrench: Common Problems](./#hammer_and_wrench-common-problems)
  - [:books: References](./#books-references)

## :telescope: Overview

The CMR CLI (`cmr`) automates chimera-lab repositories managing documentation validation, milestones, issues, labels, and git operations for submodules and templates. It unifies discovery, GitHub resources, and template workflows.

Current development phase prioritizes the local-first planning workflow:

- `settings.json` is the source of truth for label and milestone definitions (grouped by key).
- `meta.json` is the source of truth for repository metadata and issue planning state.
- GitHub synchronization is explicit via `check`, `apply`, `push`, `pull`, and `sync` commands.

## :triangular_ruler: Technologies

- Requires Node.js 20+ and `pnpm` in the workspace.
- Build the monorepo before using the CLI entrypoint.
- Optional GitHub auth: prefer `gh auth login`; fallback token via `CHIMERA_LAB_CLI_GITHUB_API`.

```bash
pnpm install
pnpm build
cmr --help
cmr config github status
```

## :building_construction: Structure

### :building_construction: Command Groups

- `config` repository and organization settings configuration.
- `meta` repository metadata management (`meta.json`).
- `docs` unified documentation: list, validate, fix, agents, knowledge, prompts.
- `ls` list files by documentation status.
- `org` organization-wide discovery (table, json, tree, graphml).
- `repo` repository operations (init, status, issues, milestones, labels, templates).
- `submodules` git submodule management.
- `utils` cache and graph utilities.
- `wd` working directory navigation.
- `project` project management and discovery.

### :building_construction: Commands & Subcommands

#### :building_construction: cmr config

##### :building_construction: cmr config show

- Show current configuration: environment, paths, settings, effective config, trace.
- Options: `--json`, `--effective`, `--trace`, `--template <template>`.

##### :building_construction: cmr config github

- Show GitHub backend selection and authentication status.

##### :building_construction: cmr config rules

- List available validation rules.
- Options: `--json`.

##### :building_construction: cmr config headers list

- List all typed headers with emoji, variable flag, and description.
- Options: `--json`.

##### :building_construction: cmr config headers prompts

- Show header prompt mappings from settings (`llm.headerPrompts`).
- Maps typed header names to default prompts for `<!-- llm<HeaderName> -->` directives.
- Options: `--json`.

##### :building_construction: cmr config org

- Manage organization configuration files and settings.
- `init` create organization settings if not present.
- `show` display organization settings (table or `--json`).
- `edit` open organization settings in `$EDITOR`.
- `validate` validate against `RepoSettingsSchema`, detect unknown keys, report warnings (`--json`).
- `reset` overwrite organization settings with defaults (`--force` to skip confirmation).

##### :building_construction: cmr config repo

- Manage repository-level settings (`settings.json`).
- `init` create repository settings if not present.
- `show` display repository settings (table, `--json`, `--effective`, `--trace`).
- `edit` open repository settings in `$EDITOR`.
- `validate` validate against `RepoSettingsSchema`, detect unknown keys as warnings (`--json`, `--effective`, `--trace`).
- `expand` fill in all Zod defaults to settings (`--dry-run`, `--effective`, `--trace`).
- `minimize` remove empty/default values from settings (`--dry-run`, `--effective`, `--trace`).
- `reset` overwrite repository settings with defaults (`--force` to skip confirmation).

#### :building_construction: cmr meta

- Manage repository metadata in `meta.json`.

##### :building_construction: cmr meta show

- Show repository metadata (table output or `--json`).

##### :building_construction: cmr meta validate

- Validate `meta.json` against the repository metadata schema.
- Detects unknown keys at top-level and inside `repo` object, reports as warnings.
- Options: `--json`.

##### :building_construction: cmr meta infer

- Infer metadata from repository context.
- Default mode is dry-run preview.
- Use `--apply` to persist inferred metadata to `meta.json`.
- Use `--json` for structured output in dry-run or apply mode.
- Infers `repo.project` from path when the repository is under a `.project` directory.

##### :building_construction: cmr meta reset

- Reset `meta.json` to empty defaults.
- Use `--infer` to re-infer metadata immediately after reset.
- Use `--force` to skip confirmation prompt.

##### :building_construction: cmr meta expand

- Expand metadata with all Zod-defined default values.
- Options: `--dry-run` to preview without saving.

##### :building_construction: cmr meta minimize

- Remove empty/default values from metadata.
- Options: `--dry-run` to preview without saving.

#### :building_construction: cmr docs

##### :building_construction: cmr docs list

List documentation files by category with filtering options.

##### :building_construction: cmr docs validate

Validate documentation with flexible category selection and single-file support.

##### :building_construction: cmr docs fix

Auto-fix documentation issues.

##### :building_construction: cmr docs agents

Manage AI agents: `list`, `show`, `install`, `update`, `validate`.

##### :building_construction: cmr docs knowledge

Manage knowledge base: `list`, `show`, `install`, `update`.

##### :building_construction: cmr docs prompts

Manage prompt templates: `list`, `show`, `install`, `update`.

##### :building_construction: cmr docs render

- Render a markdown file by resolving all directives in order: `{{variables}}`, i18n, fragments, llm.
- Output goes to stdout by default; use `-o <file>` to write in-place or to another path.
- Options:
  - `--fragments` (default: true) resolve `<!-- fragment<...> -->` directives via submodules.
  - `--i18n` (default: true) resolve `<!-- i18n<key> -->` directives.
  - `--llm` (default: true) resolve pending `<!-- llm<prompt> -->` directives and mark them as `<!--llm<prompt;applied>-->`.
  - `--llm-overwrite` re-run already-applied LLM directives and replace generated content.
  - `--fail-on-unresolved` exit with error if any directive cannot be resolved.
  - `--no-cmr` skip CMR directive resolution (5th pass).

##### :building_construction: cmr docs show

- Render a markdown file with styled terminal output.
- Arguments: `<file>` markdown file to display.
- Options: `--raw` (output plain markdown, no ANSI), `--section <header>` (show specific section), `--no-directives` (hide directive highlights).

##### :building_construction: cmr docs templates

- Template-based documentation operations (stub commands for future use).
- Subcommands: `format`, `preview`, `validate`, `apply-rules`.

#### :building_construction: cmr ls

- List files grouped by documentation status.

#### :building_construction: cmr org

##### :building_construction: cmr org list

- List organization repositories (table, JSON, tree, graphml).
- Options: `-o, --output <format>` (table, json, tree, graphml, md).

##### :building_construction: cmr org topic

- Show topic repositories with hierarchy.
- Options: `-o, --output <format>` (table, json, md).

##### :building_construction: cmr org tree

- Display repository hierarchy tree.

##### :building_construction: cmr org stats

- Show organization statistics (repository counts, suffix distribution, depth levels).

##### :building_construction: cmr org export

- Export full organization snapshot as JSON.
- Options: `-s, --section <name>` (export specific section: repos, projects, topics, stats), `-o, --output <file>` (write to file instead of stdout).

#### :building_construction: cmr repo

##### :building_construction: cmr repo init

- Initialize chimera-lab structure in an existing repository.

##### :building_construction: cmr repo deinit

- Remove chimera-lab structure (use `--keep-metadata` to retain settings).

##### :building_construction: cmr repo status

- Show repository status and chimera-lab configuration.

##### :building_construction: cmr repo issues

- Manage planned and synced issues with a two-state model:
  - Local planned issues grouped by milestone in `meta.json -> repo.issues.{milestone}`.
  - Synced GitHub snapshot in `meta.json -> repo.issues.synced`.
- Main lifecycle commands:
  - `list --local [-m <milestone>]` inspect local grouped issues.
  - `plan` create local planned issue records.
  - `check` diff local planned issues against live GitHub issues.
  - `push` create missing planned issues on GitHub.
  - `pull` refresh synced cache from GitHub.
  - `sync` synchronize full GitHub issue state to synced cache.

##### :building_construction: cmr repo milestones

- Manage milestone definitions and GitHub milestone state.
- Main lifecycle commands:
  - `list --local [-g <group>]` inspect effective definitions from settings.
  - `plan [-g <group>]` define milestones locally in settings.
  - `check [-g <group>]` compare effective definitions with GitHub.
  - `apply [-g <group>]` create missing milestones on GitHub.
  - `sync [-g <group>]` import GitHub milestones into settings definitions.

##### :building_construction: cmr repo labels

- Manage label definitions and GitHub label state.
- Main lifecycle commands:
  - `list --local [-g <group>]` inspect effective definitions from settings.
  - `plan [-g <group>]` define labels locally in settings.
  - `check [-g <group>]` compare effective definitions with GitHub.
  - `apply [-g <group>]` create missing labels on GitHub.
  - `sync [-g <group>]` import GitHub labels into settings definitions.

##### :building_construction: cmr repo template

- Access template operations for the current repository.

##### :building_construction: cmr repo template list

- List all templates available in the local organization checkout.
- Shows template name and location for each template.
- Options: none.

##### :building_construction: cmr repo template install

- Install a template reference for the current repository.
- Options: `--submodule` (add as git submodule), `--ssh` (use SSH URL), `--copy-docs` (copy template files on install), `-f/--force` (replace without prompt).
- Writes template name to `meta.json → repo.template` (source of truth).

##### :building_construction: cmr repo template uninstall

- Remove the template reference from the current repository.
- Options: `--submodule` (also remove the submodule from disk).

##### :building_construction: cmr repo template detect

- Detect the template for the current repository from installed reference or repo name suffix.

##### :building_construction: cmr repo template show

- Show template files available in the resolved template for the current repository.
- Displays managed files (README, CHANGELOG, .github/, docs/, etc.) that are tracked by the template.
- Options: none.

##### :building_construction: cmr repo template diff

- Show differences between repository and template.
- Reports missing files (in template but not in repo) and outdated files (diverged).
- New files (in repo but not in template) can be listed with options compatible with the Python flow.
- Options:
  - `--summary` (show summary only without file listing)
  - `--list-new-files` (list files in repository that do not exist in template)
  - `--list-new-files-pattern <glob>` (filter listed new files by glob, for example `*.md` or `docs/**`)
- Exit code 1 if managed files diverged, or when new files are listed and matches are found.

##### :building_construction: cmr repo template validate (deprecated)

- DEPRECATED: use `cmr repo template diff` instead.
- Keeps backward compatibility and accepts the same options as `diff`: `--summary`, `--list-new-files`, `--list-new-files-pattern <glob>`.

##### :building_construction: cmr repo template update

- Apply template updates, including variables and submodule handling.

##### :building_construction: cmr repo template reset

- Reset documentation from the template (use `--overwrite` to replace files).

#### :building_construction: cmr submodules

- Manage git submodules tracked by chimera-lab.

#### :building_construction: cmr utils

##### :building_construction: cmr utils cache

- Cache maintenance: `stats`, `invalidate`, `clear`.

##### :building_construction: cmr utils graph template

- Show template usage statistics across repositories.

#### :building_construction: cmr wd

- Print working directory context.

##### :building_construction: cmr wd org

- Show organization path configured for the workspace.

##### :building_construction: cmr wd repo

- Show repository path for the current working directory.

#### :building_construction: cmr project

##### :building_construction: cmr project list

- List all projects in the organization.
- Options: `-o, --output <format>` (table, json, md), `--json`.

##### :building_construction: cmr project show

- Show details for a specific project including metadata and member repositories.
- Arguments: `<name>` project name (with or without `.project` suffix).
- Options: `-o, --output <format>` (table, json, md), `--json`.

##### :building_construction: cmr project tree

- Display project hierarchy with member repositories.

## :world_map: Guides

### :compass: Step: Discover repositories

```bash
cmr org list # Table view
cmr org tree # Tree hierarchy
cmr project list    # List projects
cmr org export      # Full organization snapshot as JSON
cmr docs show README.md  # View styled markdown in terminal
```

### :compass: Step: Manage documentation

```bash
cmr docs list -c agents     # List agents
cmr docs check              # Validate all
cmr docs check README.md    # Validate file
cmr docs fix --dry-run      # Preview fixes
cmr docs check --tags       # Verify tag directives across submodules
cmr docs fix --tags         # Generate/apply tag directives
cmr meta show               # Inspect metadata
cmr meta infer --apply      # Infer and persist metadata
```

### :compass: Step: Manage configuration and metadata

Lifecycle for settings and metadata, including validation, expansion, reset, and custom variables.

```bash
# Inspect current state
cmr config repo show                  # View repo settings
cmr config org show                   # View org settings
cmr meta show                         # View metadata

# Validate with schema and detect unknown keys
cmr config repo validate              # Schema + unknown key warnings
cmr config org validate               # Schema + unknown key warnings
cmr meta validate                     # Schema + unknown key warnings

# Expand / minimize settings (fill defaults or strip empties)
cmr config repo expand --dry-run      # Preview expanded settings
cmr config repo minimize --dry-run    # Preview minimized settings
cmr meta expand --dry-run             # Preview expanded metadata
cmr meta minimize --dry-run           # Preview minimized metadata

# Reset to defaults (confirmation required unless --force)
cmr config repo reset                 # Reset settings.json
cmr config org reset                  # Reset org settings.json
cmr meta reset                        # Reset meta.json to {}
cmr meta reset --infer                # Reset and re-infer from context

# Custom template variables via settings.json metadata
cmr config repo edit                  # Add metadata keys for {{var.*}} placeholders
cmr docs render README.md             # Variables resolve during render
```

#### :compass: Header prompts — `llm.headerPrompts`

Configure default prompts per typed header for LLM directives. When `<!-- llm<Overview> -->` is rendered, the prompt is resolved from settings instead of requiring inline text.

**Settings example** (in `settings.json`):

```json
{
  "llm": {
    "headerPrompts": {
      "Overview": "Write a concise project overview paragraph.",
      "Technologies": "List the key technologies and their roles.",
      "Structure": "Describe the project structure and organization."
    }
  }
}
```

During `cmr docs render`, an LLM directive like `<!-- llm<Overview> -->` will use the prompt from `llm.headerPrompts.Overview` instead of the literal directive text. If no mapping exists, the directive text is used as-is.

Header prompts cascade through org → repo settings via ConfigResolver.

```bash
cmr config headers prompts             # Show current header prompt mappings
cmr config headers prompts --json      # JSON output
```

#### :compass: Display colors — `display.colors`

Customize terminal output colors for `cmr docs show` and markdown rendering.

**Settings example** (in `settings.json`):

```json
{
  "display": {
    "colors": {
      "h1": "bold.yellow",
      "h2": "bold.magenta",
      "h3": "dim.bold",
      "code": "green",
      "hr": "dim",
      "table.header": "bold",
      "directive.cmr": "magenta",
      "directive.fragment": "yellow",
      "directive.llm": "green",
      "directive.i18n": "blue"
    }
  }
}
```

Values are chalk method chains — methods separated by dots (e.g., `bold.cyan`, `dim.yellow`). Invalid chains fall back to defaults.

**Available elements:**

| Element | Default | Description |
|---------|---------|-------------|
| `h1` | `bold.cyan` | Level 1 heading |
| `h2` | `bold` | Level 2 heading |
| `h3` | `dim.bold` | Level 3 heading |
| `code` | `gray` | Code block content |
| `hr` | `dim` | Horizontal rule |
| `table.header` | `bold` | Table header row |
| `directive.cmr` | `magenta` | CMR directive highlights |
| `directive.fragment` | `yellow` | Fragment directive highlights |
| `directive.llm` | `green` | LLM directive highlights |
| `directive.i18n` | `blue` | i18n directive highlights |

Display colors cascade through org → repo settings via ConfigResolver.

### :compass: Step: Manage templates

Full lifecycle to set up and maintain a template reference in a repository.

```bash
# 1. Discover available templates
cmr repo template list

# 2. Install template (as submodule; copies initial docs)
cmr repo template install app.template --submodule --copy-docs

# 3. Confirm installation
cmr repo template detect
cmr meta infer --apply   # persist inferred repo.type and repo.template

# 4. Show template files in current repository
cmr repo template show

# 5. Check differences between repo and template
cmr repo template diff

# 5a. List new files not present in template
cmr repo template diff --list-new-files

# 5b. List only matching new files
cmr repo template diff --list-new-files-pattern "docs/**"

# 6. Pull latest changes from the template
cmr repo template update

# 7. Reset a specific file back to template source
cmr repo template reset --overwrite
```

### :compass: Step: Render a template document

Render resolves all directives in a markdown source file, producing a fully instantiated document. Each directive type addresses a different concern: identity, localization, content composition, and AI generation.

#### :compass: Rendering pipeline

Directives are resolved in this strict order — each pass runs on the output of the previous:

```text
Source file
  │
  ├─ 1. Template variables   {{org.name}}, {{repo.type}}, {{var.author}}
  │
  ├─ 2. i18n directives      <!-- i18n<pt.global.intro> -->
  │
  ├─ 3. Fragment directives   <!-- fragment<submodule@arts.topic/README.md#Overview> -->
  │
  ├─ 4. LLM directives       <!-- llm<write overview paragraph> -->
  │
  ├─ 5. CMR directives       <!-- cmr:<project.list> -->
  │
  └─ Rendered output
```

Each pass can be toggled independently with `--no-fragments`, `--no-i18n`, or `--no-llm`. Unresolved directives remain as-is in the output unless `--fail-on-unresolved` is set.

#### :compass: Template variables — `{{key}}`

Replace simple placeholders with values from org/repo context and custom settings.

| Variable | Source | Example |
|----------|--------|---------|
| `{{org.name}}` | Organization directory name | `chimera-lab.org` |
| `{{repo.name}}` | `meta.json → repo.name` or directory basename | `chimera-lab-cli.app` |
| `{{repo.type}}` | `meta.json → repo.type` | `app` |
| `{{var.<key>}}` | `settings.json → metadata.<key>` | `{{var.author}}` → `Jane Doe` |

Custom variables example in `settings.json`:

```json
{ "metadata": { "author": "Jane Doe", "year": "2026" } }
```

```markdown
Maintained by {{var.author}} — {{var.year}}.
```

#### :compass: i18n directives — `<!-- i18n<locale.file.key> -->`

Embed locale-specific content from structured JSON language files. Enables multilingual documentation from a single source.

**Directory structure:**

```text
docs/lang/
  ├── en/
  │   ├── global.json       { "intro": "Welcome to..." }
  │   └── commands.json     { "docs": { "description": "..." } }
  └── pt/
      ├── global.json       { "intro": "Bem-vindo ao..." }
      └── commands.json     { "docs": { "description": "..." } }
```

**Syntax:** `<!-- i18n<{locale}.{file}.{dotted.key}> -->`

```markdown
<!-- i18n<en.global.intro> -->
<!-- i18n<pt.commands.docs.description> -->
```

Nested keys are supported via dot notation — `commands.docs.description` navigates `json.docs.description`. Resolution is cached per file.

**Commands:**

```bash
cmr docs i18n list [files...]     # Show all i18n directives with line numbers
cmr docs i18n check [files...]    # Validate all directives resolve (exit 1 on failures)
cmr docs i18n locales             # List available locales and their files
```

#### :compass: Fragment directives — `<!-- fragment<source#anchor> -->`

Inline external markdown content from local files, git submodules, or GitHub repositories. The primary mechanism for composing documentation from shared sources.

**Providers:**

| Provider | Syntax | Example |
|----------|--------|---------|
| Local | `./path/file.md#section` | `<!-- fragment<./docs/api.md#Concepts> -->` |
| Submodule | `submodule@name/path#section` | `<!-- fragment<submodule@arts.topic/README.md#Overview> -->` |
| GitHub | `github@owner/repo/blob/ref/path#section` | `<!-- fragment<github@chimera-lab/cli/blob/main/README.md#Intro> -->` |

**Selection modes** — control what part of the matched section to include:

| Mode | Syntax prefix | Includes |
|------|---------------|----------|
| `section` (default) | `file.section@` | Header line + body content |
| `content` | `file.content@` | Body content only (no header) |
| `header` | `file.header@` | Header line only |

```markdown
<!-- fragment<file.section@./README.md#Overview> -->   <!-- full section -->
<!-- fragment<file.content@./README.md#Overview> -->   <!-- body only -->
<!-- fragment<file.header@./README.md#Overview> -->    <!-- header only -->
```

Submodules are auto-initialized during fragment resolution and restored to their previous state after. GitHub fragments are cached and authenticated via `CHIMERA_LAB_CLI_GITHUB_API` token.

#### :compass: LLM directives — `<!-- llm<prompt> -->`

Mark sections for AI content generation. The directive contains the generation prompt and tracks whether content has been applied.

**Lifecycle:**

```text
1. Author writes:    <!-- llm<write overview paragraph> -->
2. Run render:       cmr docs render file.md -o file.md
3. LLM generates:    content inserted below directive
4. Marked applied:   <!-- llm<write overview paragraph;applied> -->
5. Re-generate:      cmr docs render file.md -o file.md --llm-overwrite
```

Pending directives (`<!-- llm<prompt> -->`) are processed during render. Applied directives (`<!-- llm<prompt;applied> -->`) are skipped unless `--llm-overwrite` is set.

The prompt can reference file/section context using `#file#section` syntax, resolved by the ContextBuilder.

**Header prompt resolution:** When a typed header name (e.g., `Overview`, `Technologies`) is used as the LLM directive prompt text, the system first checks `llm.headerPrompts` in settings for a mapped prompt. This allows standardizing prompts across files by configuring them once in settings.

**Commands:**

```bash
cmr docs llm list [files...]              # Show all LLM directives
cmr docs llm context FILE [-l LINE]       # Show context for a directive
cmr docs llm export FILE -o output.md     # Export context to file
cmr docs llm status                       # Check LLM backend availability
cmr docs llm run FILE [-l LINE] [--apply] # Execute LLM on a specific directive
```

#### :compass: Tag directives — `<!-- llm<tags:name> -->`

A specialized LLM directive that generates standardized tags for submodules by analyzing their name, suffix type, and metadata.

```bash
cmr docs check --tags                     # Report tag directive status per submodule
cmr docs fix --tags                       # Create/apply tag directives
cmr docs fix --tags --overwrite           # Regenerate existing tags
```

Status per submodule: `missing` (no directive), `pending` (directive exists, not applied), `applied` (content generated).

#### :compass: Render commands

```bash
# Preview to stdout (non-destructive)
cmr docs render README.md

# Write the rendered output back to the same file
cmr docs render README.md -o README.md

# Selective rendering (disable specific passes)
cmr docs render README.md --no-llm
cmr docs render README.md --no-fragments
cmr docs render README.md --no-i18n

# Re-run and overwrite already-applied LLM blocks
cmr docs render README.md -o README.md --llm-overwrite

# Fail explicitly if any directive cannot be resolved
cmr docs render README.md -o README.md --fail-on-unresolved

# Validate result after render
cmr docs check README.md
```

#### :compass: Validation and fixing

Validation rules enforce structural consistency across all markdown files. Rules are grouped by category: headers, links, lists, tables, structure.

```bash
# Validate
cmr docs check                           # All markdown files
cmr docs check README.md                 # Single file
cmr docs check -r header-emoji -r toc    # Only specific rules
cmr docs check -x broken-link            # All rules except one

# Fix (auto-correct fixable issues)
cmr docs fix --dry-run                   # Preview fixes
cmr docs fix -r header-emoji             # Fix specific rule
cmr docs fix --emoji                     # Render emoji (not shortcodes)
```

Rules can be disabled or configured per-repo via `settings.json`:

```json
{
  "validation": {
    "disabledRules": ["broken-link"],
    "ruleConfig": { "toc": { "headerFormat": "## :book: Table of Contents" } }
  }
}
```

Available rules: `header-emoji`, `header-hierarchy`, `header-inheritance`, `typed-header-content`, `code-block`, `broken-link`, `link-format`, `ordered-list`, `table-format`, `toc`.

### :compass: Step: Use CMR directives

CMR directives embed CLI command output directly in markdown documents. During rendering (5th pass), each directive is replaced with the live output from the corresponding `cmr` command.

**Syntax:** `<!-- cmr:<group.subcommand[key=value,...]> -->`

**Available commands:**

| Command | Output |
|---------|--------|
| `project.list` | Table of all projects with description and tags |
| `project.tree` | Nested project hierarchy with member repos |
| `org.list` | Table of all repositories |
| `org.list[suffix=app]` | Filtered table by suffix |
| `org.topic` | Table of topic repositories |
| `org.stats` | Organization statistics |

**Parameters** are optional and enclosed in brackets, comma-separated:

```markdown
<!-- cmr:<org.list[suffix=app,pattern=cli]> -->
```

**Render workflow:**

```bash
# Preview with CMR directives resolved
cmr docs render README.md

# Write resolved output to file
cmr docs render README.md -o README.md

# Skip CMR resolution
cmr docs render README.md --no-cmr

# View rendered file in terminal
cmr docs show README.md
```

### :compass: Step: GitHub resources

```bash
# Issues: local planning and GitHub reconciliation
cmr repo issues list --local
cmr repo issues plan -t "Define API contract" -m "3 - Building"
cmr repo issues check
cmr repo issues push

# Milestones: settings definitions -> GitHub
cmr repo milestones list --local
cmr repo milestones check
cmr repo milestones apply

# Labels: settings definitions -> GitHub
cmr repo labels list --local
cmr repo labels check
cmr repo labels apply
```

## :hammer_and_wrench: Common Problems

- If GitHub operations fail, run `cmr config github status` and authenticate with `gh auth login`.
- Ensure you are inside a repository with `.chimera-lab/` metadata for repo-scoped commands.
- Use `--help` on any command to inspect arguments and flags.

## :books: References

- [:page_facing_up: ../../README.md](../../README.md)
- [:page_facing_up: ../STRUCTURE.md](../STRUCTURE.md)
- [:page_facing_up: ../ORGANIZATION.md](../ORGANIZATION.md)
