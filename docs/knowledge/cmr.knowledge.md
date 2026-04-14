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
        - [:building_construction: cmr config org](./#building_construction-cmr-config-org)
        - [:building_construction: cmr config repo](./#building_construction-cmr-config-repo)
        - [:building_construction: cmr config github status](./#building_construction-cmr-config-github-status)
      - [:building_construction: cmr meta](./#building_construction-cmr-meta)
        - [:building_construction: cmr meta show](./#building_construction-cmr-meta-show)
        - [:building_construction: cmr meta validate](./#building_construction-cmr-meta-validate)
        - [:building_construction: cmr meta infer](./#building_construction-cmr-meta-infer)
      - [:building_construction: cmr docs](./#building_construction-cmr-docs)
        - [:building_construction: cmr docs list](./#building_construction-cmr-docs-list)
        - [:building_construction: cmr docs validate](./#building_construction-cmr-docs-validate)
        - [:building_construction: cmr docs fix](./#building_construction-cmr-docs-fix)
        - [:building_construction: cmr docs agents](./#building_construction-cmr-docs-agents)
        - [:building_construction: cmr docs knowledge](./#building_construction-cmr-docs-knowledge)
        - [:building_construction: cmr docs prompts](./#building_construction-cmr-docs-prompts)
        - [:building_construction: cmr docs render](./#building_construction-cmr-docs-render)
        - [:building_construction: cmr docs templates](./#building_construction-cmr-docs-templates)
      - [:building_construction: cmr ls](./#building_construction-cmr-ls)
      - [:building_construction: cmr org](./#building_construction-cmr-org)
        - [:building_construction: cmr org list](./#building_construction-cmr-org-list)
        - [:building_construction: cmr org topic](./#building_construction-cmr-org-topic)
        - [:building_construction: cmr org tree](./#building_construction-cmr-org-tree)
      - [:building_construction: cmr repo](./#building_construction-cmr-repo)
        - [:building_construction: cmr repo init](./#building_construction-cmr-repo-init)
        - [:building_construction: cmr repo deinit](./#building_construction-cmr-repo-deinit)
        - [:building_construction: cmr repo status](./#building_construction-cmr-repo-status)
        - [:building_construction: cmr repo issues](./#building_construction-cmr-repo-issues)
        - [:building_construction: cmr repo milestones](./#building_construction-cmr-repo-milestones)
        - [:building_construction: cmr repo labels](./#building_construction-cmr-repo-labels)
        - [:building_construction: cmr repo template](./#building_construction-cmr-repo-template)
        - [:building_construction: cmr repo template available](./#building_construction-cmr-repo-template-available)
        - [:building_construction: cmr repo template install](./#building_construction-cmr-repo-template-install)
        - [:building_construction: cmr repo template uninstall](./#building_construction-cmr-repo-template-uninstall)
        - [:building_construction: cmr repo template detect](./#building_construction-cmr-repo-template-detect)
        - [:building_construction: cmr repo template list](./#building_construction-cmr-repo-template-list)
        - [:building_construction: cmr repo template validate](./#building_construction-cmr-repo-template-validate)
        - [:building_construction: cmr repo template update](./#building_construction-cmr-repo-template-update)
        - [:building_construction: cmr repo template reset](./#building_construction-cmr-repo-template-reset)
      - [:building_construction: cmr submodules](./#building_construction-cmr-submodules)
      - [:building_construction: cmr utils](./#building_construction-cmr-utils)
        - [:building_construction: cmr utils cache](./#building_construction-cmr-utils-cache)
        - [:building_construction: cmr utils graph template](./#building_construction-cmr-utils-graph-template)
      - [:building_construction: cmr wd](./#building_construction-cmr-wd)
        - [:building_construction: cmr wd org](./#building_construction-cmr-wd-org)
        - [:building_construction: cmr wd repo](./#building_construction-cmr-wd-repo)
  - [:world_map: Guides](./#world_map-guides)
    - [:compass: Step: Discover repositories](./#compass-step-discover-repositories)
    - [:compass: Step: Manage documentation](./#compass-step-manage-documentation)
    - [:compass: Step: Manage templates](./#compass-step-manage-templates)
    - [:compass: Step: Render a template document](./#compass-step-render-a-template-document)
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

### :building_construction: Commands & Subcommands

#### :building_construction: cmr config

##### :building_construction: cmr config org

- Manage organization configuration files and settings.

##### :building_construction: cmr config repo

- Manage repository-level settings (`settings.json`).

##### :building_construction: cmr config github status

- Show GitHub backend selection and authentication status.

#### :building_construction: cmr meta

- Manage repository metadata in `meta.json`.

##### :building_construction: cmr meta show

- Show repository metadata (table output or `--json`).

##### :building_construction: cmr meta validate

- Validate `meta.json` against the repository metadata schema.

##### :building_construction: cmr meta infer

- Infer metadata from repository context.
- Default mode is dry-run preview.
- Use `--apply` to persist inferred metadata to `meta.json`.
- Use `--json` for structured output in dry-run or apply mode.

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

##### :building_construction: cmr docs templates

- Template-based documentation operations (stub commands for future use).
- Subcommands: `format`, `preview`, `validate`, `apply-rules`.

#### :building_construction: cmr ls

- List files grouped by documentation status.

#### :building_construction: cmr org

##### :building_construction: cmr org list

- List organization repositories (table, JSON, tree, graphml).

##### :building_construction: cmr org topic

- Show topic repositories with hierarchy.

##### :building_construction: cmr org tree

- Display repository hierarchy tree.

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

##### :building_construction: cmr repo template available

- List all templates available in the local organization checkout.

##### :building_construction: cmr repo template install

- Install a template reference for the current repository.
- Options: `--submodule` (add as git submodule), `--ssh` (use SSH URL), `--copy-docs` (copy template files on install), `-f/--force` (replace without prompt).
- Writes template name to `meta.json → repo.template` (source of truth).

##### :building_construction: cmr repo template uninstall

- Remove the template reference from the current repository.
- Options: `--submodule` (also remove the submodule from disk).

##### :building_construction: cmr repo template detect

- Detect the template for the current repository from installed reference or repo name suffix.

##### :building_construction: cmr repo template list

- Show template files available in the resolved template for the current repository.

##### :building_construction: cmr repo template validate

- Check synchronization between repository files and template sources.
- Reports missing files and outdated (diverged) files.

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

## :world_map: Guides

### :compass: Step: Discover repositories

```bash
cmr org list # Table view
cmr org tree # Tree hierarchy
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

### :compass: Step: Manage templates

Full lifecycle to set up and maintain a template reference in a repository.

```bash
# 1. Discover available templates
cmr repo template available

# 2. Install template (as submodule; copies initial docs)
cmr repo template install app.template --submodule --copy-docs

# 3. Confirm installation
cmr repo template detect
cmr meta infer --apply   # persist inferred repo.type and repo.template

# 4. Check synchronization against upstream template
cmr repo template validate

# 5. Pull latest changes from the template
cmr repo template update

# 6. Reset a specific file back to template source
cmr repo template reset --overwrite
```

### :compass: Step: Render a template document

Ideal flow to fully instantiate a source document that uses directives and template variables.

Directives are resolved in this fixed order:

1. Template variables `{{org.name}}`, `{{repo.name}}`, `{{repo.type}}`, etc. — resolved from org/repo config.
2. i18n directives (`<!-- i18n<key> -->`) — swapped for locale-specific content.
3. Fragment directives (`<!-- fragment<submodule.content@path#Section> -->`) — inlined from submodule files.
4. LLM directives (`<!-- llm<prompt> -->`) — generated and marked as `<!--llm<prompt;applied>-->`.

```bash
# Preview to stdout (non-destructive)
cmr docs render README.md

# Write the rendered output back to the same file
cmr docs render README.md -o README.md

# Render to stdout, skip llm phase
cmr docs render README.md --no-llm

# Re-run and overwrite already-applied llm blocks
cmr docs render README.md -o README.md --llm-overwrite

# Fail explicitly if any directive cannot be resolved
cmr docs render README.md -o README.md --fail-on-unresolved

# Validate result after render
cmr docs check README.md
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
