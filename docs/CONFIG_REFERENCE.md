# :gear: Configuration Reference

Comprehensive guide to the chimera-lab CLI configuration system. Use this when authoring `.chimera-lab/settings.json` and `.chimera-lab/meta.json`, wiring new commands into the cascade, or troubleshooting effective values inside templates and documentation tooling.

## :book: Table of Contents

- [:gear: Configuration Reference](#gear-configuration-reference)
  - [:bookmark\_tabs: Table of Contents](#bookmark_tabs-table-of-contents)
  - [:small\_blue\_diamond: Configuration Layers](#small_blue_diamond-configuration-layers)
  - [:file\_folder: File Locations](#file_folder-file-locations)
  - [:toolbox: OrgConfig Schema](#toolbox-orgconfig-schema)
    - [Identity Fields](#identity-fields)
    - [Template Settings](#template-settings)
    - [Organization Defaults](#organization-defaults)
  - [:package: RepoConfig Schema](#package-repoconfig-schema)
    - [Repository Metadata](#repository-metadata)
    - [Overrides](#overrides)
  - [:triangular\_ruler: Default Blocks](#triangular_ruler-default-blocks)
    - [Issues Defaults](#issues-defaults)
    - [Milestones Defaults](#milestones-defaults)
    - [Labels Defaults](#labels-defaults)
    - [Docs Defaults](#docs-defaults)
    - [Agents Defaults](#agents-defaults)
    - [Prompts Defaults](#prompts-defaults)
    - [Knowledge Defaults](#knowledge-defaults)
    - [Repo Init Defaults](#repo-init-defaults)
  - [:triangular\_flag\_on\_post: EffectiveConfig Merge](#triangular_flag_on_post-effectiveconfig-merge)
    - [Cascade Logic](#cascade-logic)
    - [CLI Helpers](#cli-helpers)
  - [:hammer\_and\_wrench: Editing Workflow](#hammer_and_wrench-editing-workflow)
  - [:mag\_right: Troubleshooting Tips](#mag_right-troubleshooting-tips)

## :small_blue_diamond: Configuration Layers

1. **OrgConfig** (`.chimera-lab/settings.json`)
   - Required for every organization root.
   - Declares identity metadata plus default settings for all repositories.
1. **RepoConfig** (`{repo}/.chimera-lab/settings.json`)
   - Optional override layer for a specific repository.
   - Only include the fields that differ from the org defaults.
1. **EffectiveConfig** (in-memory)
   - Produced by `EffectiveConfig.from_configs(org, repo)`.
   - Represents the actual values used by CLI commands and utilities after applying overrides and CLI flags.

## :file_folder: File Locations

| Layer | Path | Notes | | --- | --- | --- | | Org | `{org_root}/.chimera-lab/settings.json` | Set once per organization. Use `cmr config org init` to scaffold. | | Repo | `{repo_root}/.chimera-lab/settings.json` | Optional; `cmr config repo init` creates a template. | | Templates root | `{org_root}/{template_root}` | `template_root` comes from OrgConfig; defaults to `template.topic`. |

## :toolbox: OrgConfig Schema

### Identity Fields

| Field | Type | Description | | --- | --- | --- | | `org_name` | `str` | Friendly organization name (used in substitution, help text). | | `github_org` | `str` | GitHub organization slug for API calls. | | `slogan` | `Optional[str]` | Marketing tagline or mission statement. | | `contact_email` | `Optional[str]` | Primary contact address for docs/metadata. | | `contact_url` | `Optional[str]` | Website or portal URL. |

### Template Settings

| Field | Type | Description | | --- | --- | --- | | `template_root` | `str` | Root directory containing `.template` repos (default `template.topic`). | | `defaults` | `OrgDefaults` | Container for all subsystem default blocks (see below). |

### Organization Defaults

`defaults` is a structured object with nested default groups: `repo_init`, `issues`, `milestones`, `labels`, `docs`, `agents`, `prompts`, and `knowledge`. Each group maps to the corresponding `*Defaults` model under `src/cmrlab/types/config.py`.

## :package: RepoConfig Schema

### Repository Metadata

| Field | Type | Description | | --- | --- | --- | | `repo_name` | `str` | Repository name with suffix (e.g., `cli.app`). Required. | | `description` | `Optional[str]` | Human-readable summary surfaced in docs/lists. | | `template` | `Optional[str]` | Template repo identifier (e.g., `app.template`). Drives scaffolding defaults. | | `tags` | `list[str]` | Arbitrary categorization tags for filtering/search. |

### Overrides

`overrides` is a `RepoOverrides` object with optional entries for each default block. Only specify the pieces that diverge from org defaults; everything else inherits automatically. Example:

```json
{
  "repo_name": "docs.topic",
  "template": "topic.template",
  "overrides": {
    "docs": {"auto_format": false},
    "issues": {"auto_sync": true}
  }
}
```

## :triangular_ruler: Default Blocks

Each block below can be configured in `OrgConfig.defaults` and overridden per repository.

### Issues Defaults

| Field | Type | Description | | --- | --- | --- | | `file` | `str` | Local cache filename (default `issues.json`). | | `auto_sync` | `bool` | Push/pull GitHub issues automatically. | | `default_labels` | `list[str]` | Labels applied when creating issues. | | `require_milestone` | `bool` | Enforce milestone assignment for new issues. | | `template` | `Optional[str]` | Issue template path/slug. |

### Milestones Defaults

| Field | Type | Description | | --- | --- | --- | | `file` | `str` | Cache filename (default `milestones.json`). | | `auto_sync` | `bool` | Enable background sync with GitHub milestones. | | `default_state` | `str` | Initial state for new milestones (`open` or `closed`). | | `template` | `Optional[str]` | Milestone template reference. |

### Labels Defaults

| Field | Type | Description | | --- | --- | --- | | `file` | `str` | Cache filename (default `labels.json`). | | `auto_sync` | `bool` | Sync labels with GitHub automatically. | | `label_prefixes` | `list[str]` | Standardized label prefixes (e.g., `type:`). | | `template` | `Optional[str]` | Label set template. |

### Docs Defaults

| Field | Type | Description | | --- | --- | --- | | `template` | `Optional[str]` | Documentation template identifier. | | `include_github` | `bool` | Include `.github/` docs in operations. | | `overwrite` | `bool` | Allow fixers to overwrite existing files. | | `auto_format` | `bool` | Run variable substitution automatically. | | `variable_prefix` | `str` | Opening delimiter for variables (default `{`). | | `variable_suffix` | `str` | Closing delimiter (default `}`). |

### Agents Defaults

| Field | Type | Description | | --- | --- | --- | | `directory` | `str` | Relative path to agents (default `.github/agents`). | | `file_extension` | `str` | File suffix for agent docs (default `.agent.md`). | | `require_frontmatter` | `bool` | Enforce YAML frontmatter. | | `auto_update` | `bool` | Pull updates from org defaults automatically. | | `version_tracking` | `bool` | Track versions in frontmatter. |

### Prompts Defaults

| Field | Type | Description | | --- | --- | --- | | `directory` | `str` | Relative path to prompts (default `.github/prompts`). | | `file_extension` | `str` | Prompt file suffix (default `.prompt.md`). | | `require_frontmatter` | `bool` | Enforce YAML frontmatter. | | `variable_syntax` | `str` | Prompt-level variable syntax (default `{var}`). |

### Knowledge Defaults

| Field | Type | Description | | --- | --- | --- | | `directory` | `str` | Knowledge base location (default `.github/knowledge`). | | `file_extension` | `str` | Knowledge doc suffix (default `.knowledge.md`). | | `require_headers` | `bool` | Enforce standard header sections. | | `header_pattern` | `str` | Predefined header layout (`agent`, `docs`, or custom). |

### Repo Init Defaults

| Field | Type | Description | | --- | --- | --- | | `template` | `Optional[str]` | Default template to use during `cmr repo init`. | | `validate` | `bool` | Validate repo structure after init. | | `copy_missing` | `bool` | Copy files that do not exist locally. | | `init_git` | `bool` | Initialize a git repo if missing. | | `create_chimera_lab` | `bool` | Ensure `.chimera-lab/` scaffold exists. |

## :triangular_flag_on_post: EffectiveConfig Merge

### Cascade Logic

`EffectiveConfig.from_configs(org_config, repo_config)` performs:

1. Seed each default block with the organization defaults.
1. If a `RepoConfig` is present, merge each override block (only non-null fields override the base).
1. Pass the merged structure to downstream commands, which may apply CLI flag overrides on top.

Because each block is a Pydantic model, type validation runs after merging, guarding against invalid overrides.

### CLI Helpers

```python
from cmrlab.types.config import EffectiveConfig, OrgConfig, RepoConfig

org = OrgConfig.model_validate(json.loads(org_path.read_text()))
repo = RepoConfig.model_validate(json.loads(repo_path.read_text()))
config = EffectiveConfig.from_configs(org, repo)

issues_cfg = config.issues
if issues_cfg.auto_sync:
    console.print("[green]Issues will sync automatically[/green]")
```

Use `config.get_nested("docs.auto_format")` to fetch nested properties dynamically (handy for variable substitution and template rendering).

## :hammer_and_wrench: Editing Workflow

1. Initialize configs with CLI helpers:
   - `cmr config org init`
   - `cmr config repo init`
1. Edit JSON using the reference above. Keep schema version (`version`) and `updated_at` consistent; use the `touch()` helper or CLI commands to bump timestamps.
1. Commit both `org.json` and `repo.json` when making org-wide changes to keep cascades deterministic.

## :mag_right: Troubleshooting Tips

- Missing file errors usually mean `.chimera-lab/settings.json` or `.chimera-lab/meta.json` is absent—rerun the init commands.
- If overrides appear ignored, verify the JSON field names match the schema (e.g., `auto_sync`, not `autosync`).
- Use `VariableContext.from_configs(org, repo)` to inspect flattened values for substitution; it reads from the same config models documented above.
- When CLI output references `DocumentStatus` or template detection, it relies on these config defaults—double-check `agents`, `prompts`, and `docs` blocks first.
