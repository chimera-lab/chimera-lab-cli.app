# :busts_in_silhouette: Agents & Prompts Guide

## :bookmark_tabs: Table of Contents

- [:busts_in_silhouette: Agents & Prompts Guide](#busts_in_silhouette-agents--prompts-guide)
  - [:bookmark_tabs: Table of Contents](#bookmark_tabs-table-of-contents)
  - [:sparkles: Overview](#sparkles-overview)
  - [:open_file_folder: Directory Layout](#open_file_folder-directory-layout)
  - [:scroll: Frontmatter Schema](#scroll-frontmatter-schema)
  - [:triangular_ruler: Required Sections](#triangular_ruler-required-sections)
  - [:traffic_light: Document Status Lifecycle](#traffic_light-document-status-lifecycle)
  - [:hammer_and_wrench: CLI Workflows](#hammer_and_wrench-cli-workflows)
    - [Listing & Discovery](#listing--discovery)
    - [Inspecting Documents](#inspecting-documents)
    - [Installing Documents](#installing-documents)
    - [Updating Documents](#updating-documents)
    - [Validating Structure](#validating-structure)
  - [:link: Prompt Variables & Substitution](#link-prompt-variables--substitution)
  - [:package: Collections & Automation Hooks](#package-collections--automation-hooks)
  - [:warning: Troubleshooting](#warning-troubleshooting)

## :sparkles: Overview

The `cmr docs agents` and `cmr docs prompts` command groups coordinate organizational templates with repository-level overrides. Agents codify Copilot roles and operating procedures, while prompts store reusable task templates. Both asset types share the same frontmatter schema and document lifecycle managed by the utilities in [src/cmrlab/types/agents.py](src/cmrlab/types/agents.py).

## :open_file_folder: Directory Layout

| Layer | Agents Path | Prompts Path | Notes |
| --- | --- | --- | --- |
| Org defaults | `{org_root}/.chimera-lab/agents/` | `{org_root}/.chimera-lab/prompts/` | Seeded by platform team; tracked per organization. |
| Repository | `{repo}/.github/agents/` | `{repo}/.github/prompts/` | Created automatically when you run install/update commands. |

The directories above can be overridden in `OrgConfig.defaults.agents` and `OrgConfig.defaults.prompts` (see [.github/docs/CONFIG_REFERENCE.md](.github/docs/CONFIG_REFERENCE.md)). Commands consult these settings via Walker so paths never need to be hardcoded.

## :scroll: Frontmatter Schema

Agents, prompts, and knowledge documents all share the `Frontmatter` model defined in [src/cmrlab/types/agents.py](src/cmrlab/types/agents.py).

| Field | Requirement | Description |
| --- | --- | --- |
| `name` | Required | Kebab-case identifier (validated on load). |
| `description` | Required | Human-readable summary. |
| `version` | Required | `X.Y.Z` semantic version (used for updates and compatibility). |
| `tags` | Optional | Categorization labels. |
| `dependencies` | Optional | Other docs that must be installed first. |
| `author`, `created_at`, `updated_at` | Optional | Provenance metadata. |
| `role`, `mode` | Optional (agents) | Role description + Copilot mode identifier. |
| `category`, `references` | Optional (knowledge) | Knowledge-only metadata (included for completeness). |

Frontmatter parsing and validation is centralized through `FrontmatterParser` and `Frontmatter` so every command benefits from consistent error messages.

## :triangular_ruler: Required Sections

Header patterns ensure markdown content follows a predictable structure.

| Document | Required Sections | Notes |
| --- | --- | --- |
| Agent | `Role`, `Main Goal`, `Limitations`, `Knowledge Base`, `Operational Instructions`, `Success Criteria` | Enforced by `AgentDocument.validate_structure()`. |
| Prompt | `Purpose`, `Input`, `Output`, `Examples` | Enforced by `PromptDocument.validate_structure()`. |

Missing sections or incorrect ordering show up during `cmr docs agents validate` / `cmr docs prompts show`.

## :traffic_light: Document Status Lifecycle

`DocumentStatus` (see [src/cmrlab/types/agents.py](src/cmrlab/types/agents.py#L66-L96)) communicates how repo copies relate to org defaults:

| Status | Meaning |
| --- | --- |
| `available` | Only exists in org defaults; ready to install. |
| `installed` | Matches the org version and content. |
| `customized` | Repo copy differs from org defaults. |
| `local` | Exists only in the repository. |
| `outdated` | Repo version is older than org defaults. |

`cmr docs agents list` and `cmr docs prompts list` render these values with emoji shortcodes so you can triage at a glance.

## :hammer_and_wrench: CLI Workflows

All commands live in [src/cmrlab/commands/agents.py](src/cmrlab/commands/agents.py) and [src/cmrlab/commands/prompts.py](src/cmrlab/commands/prompts.py).

### Listing & Discovery

```bash
cmr docs agents list --verbose
cmr docs prompts list --org-only
```

- Discovers org + repo directories using Walker helpers.
- Displays name, version, and status; `--verbose` adds description plus `role`/variable summaries.
- `--org-only` or `--repo-only` filters views when you need a single source.

### Inspecting Documents

```bash
cmr docs agents show cli-developer
cmr docs prompts show release-plan --location org
```

`show` renders frontmatter, validation results, and a markdown preview (first 20 lines). Prompt inspection also lists detected template variables via `PromptDocument.extract_variables()` so you know which config fields must exist before substitution.

### Installing Documents

```bash
cmr docs agents install cli-developer
cmr docs prompts install release-plan --force
```

- Copies `.md` files from org defaults into `.github/` directories.
- Creates timestamped backups unless `--no-backup` is set.
- Surfaces dependencies or template variables after install so you can pull related assets before running workflows.

### Updating Documents

```bash
cmr docs agents update --dry-run
cmr docs prompts update release-plan --force
```

- Compares versions using `Frontmatter.is_newer_than()` and only touches `outdated` entries by default.
- `--force` lets you replace customized files (backups still apply unless `--no-backup`).
- Dry-run mode prints the upgrade table without copying files so you can review impact before committing.

### Validating Structure

```bash
cmr docs agents validate --location all --strict
cmr docs prompts validate release-plan
```

Validation runs header-pattern checks plus frontmatter verification. `--strict` exits with code 1 if any document fails, which is ideal for CI. Missing dependencies or malformed frontmatter lines show up with actionable console messages.

## :link: Prompt Variables & Substitution

Prompt documents frequently embed `{variable}` placeholders. Use `PromptDocument.extract_variables()` to surface them and the helpers in [src/cmrlab/utils/substitution.py](src/cmrlab/utils/substitution.py) (see [.github/docs/VARIABLE_SUBSTITUTION.md](.github/docs/VARIABLE_SUBSTITUTION.md)) to preview, validate, or apply substitutions during docs workflows. Always ensure `OrgConfig.defaults.docs.variable_prefix/variable_suffix` matches the syntax used inside prompts if you deviate from `{}` delimiters.

## :package: Collections & Automation Hooks

`AgentCollection` and `PromptCollection` in [src/cmrlab/types/agents.py](src/cmrlab/types/agents.py#L520-L620) expose helpers for:

- Fetching by tag, role, or category.
- Locating outdated/customized entries across entire organizations.
- Validating dependency graphs before running installs.

Future automation (sync jobs, dashboards, CI checks) should consume these collections instead of shelling out to CLI commands, ensuring business logic stays in Python.

## :warning: Troubleshooting

- **Directory not found:** Run `cmr config org init` to generate `.chimera-lab/config/org.json`, then re-run the command from inside a repo so Walker can locate roots.
- **Missing frontmatter:** All agent/prompt files must start with `---` YAML metadata. Use an existing org template as reference.
- **Version mismatches:** Use semantic versions; non-numeric parts trigger validation errors and block updates.
- **Dependency loops:** `AgentCollection.validate_dependencies()` flags missing or circular references. Install dependencies in the order reported by the CLI.
- **Customized files overwritten:** Always check `--dry-run` output before passing `--force` and keep the automatic backups that commands create.
