# :recycle: Variable Substitution Guide

## :book: Table of Contents

- [:recycle: Variable Substitution Guide](#recycle-variable-substitution-guide)
  - [:bookmark\_tabs: Table of Contents](#bookmark_tabs-table-of-contents)
  - [:sparkles: Overview](#sparkles-overview)
  - [:key: Variable Syntax](#key-variable-syntax)
    - [Scopes](#scopes)
    - [Formatting and Defaults](#formatting-and-defaults)
  - [:gear: Building VariableContext](#gear-building-variablecontext)
    - [Config Sources](#config-sources)
    - [Delimiter Settings](#delimiter-settings)
  - [:hammer\_and\_wrench: Helper Functions](#hammer_and_wrench-helper-functions)
    - [substitute\_text](#substitute_text)
    - [substitute\_text\_with\_changes](#substitute_text_with_changes)
    - [preview\_substitution](#preview_substitution)
    - [validate\_text](#validate_text)
  - [:triangular\_ruler: CLI Workflow](#triangular_ruler-cli-workflow)
  - [:warning: Error Handling & Validation](#warning-error-handling-validation)
  - [:mag\_right: Troubleshooting Tips](#mag_right-troubleshooting-tips)
  - [:books: Reference Models](#books-reference-models)

## :sparkles: Overview

The variable substitution engine replaces `{scope.path}` placeholders with values drawn from organization config, repository overrides, and the runtime environment. The system centralizes parsing, formatting, statistics, and error handling so every command produces identical output and validation behavior.

- Context assembly lives in `VariableContext` and flattens nested config data into dot-notation keys.
- Helper functions in `cmrlab/utils/substitution.py` perform substitution, previews, and validations without duplicating regex logic.
- CLI commands such as `cmr docs format apply/preview/validate` call these helpers to ensure a consistent experience.

## :key: Variable Syntax

### Scopes

| Syntax | Description | Fallback Behavior | | --- | --- | --- | | `{org.org_name}` | Values from `OrgConfig` | None (org data only) | | `{repo.description}` | Repo overrides with automatic org fallback | Falls back to org if repo field missing | | `{this-repo.template}` | Repo-only data | No fallback (strict) | | `{env.CHIMERA_LAB_CLI_ORG_PATH}` | Environment variables | None |

### Formatting and Defaults

Variables optionally include formatting and default values:

```
{scope.path.to.value:format|default}
```

Supported formats: `raw`, `upper`, `lower`, `title`, `capitalize`. Defaults apply only when the target field is missing or empty. Example:

- `{org.slogan:title}` → Title-cases the org slogan.
- `{repo.version|0.1.0}` → Inserts `0.1.0` when no version is set.

## :gear: Building VariableContext

### Config Sources

`VariableContext.from_configs(org_config, repo_config, env_data)` accepts Pydantic config instances or plain dictionaries. It flattens nested JSON into dot-notation keys and stores optional environment variables:

```python
import os

from cmrlab.types.config import OrgConfig, RepoConfig
from cmrlab.types.variables import VariableContext

org = OrgConfig.model_validate_json(org_path.read_text())
repo = RepoConfig.model_validate_json(repo_path.read_text())
context = VariableContext.from_configs(org, repo, dict(os.environ))
```

Flattening behavior turns nested dicts and lists into addressable keys, so `{repo.defaults.docs.auto_format}` just works. See [.github/docs/CONFIG_REFERENCE.md](.github/docs/CONFIG_REFERENCE.md) for the available config fields.

### Delimiter Settings

`VariableContext` respects the `variable_prefix` and `variable_suffix` fields from docs defaults (configured in `OrgConfig.defaults.docs`). This allows templates that prefer `[[var]]` or other delimiters:

```python
context.variable_prefix = "[["
context.variable_suffix = "]]"
pattern = context.get_regex_pattern()
```

Always modify the context instance before invoking helper functions so every downstream call shares the same syntax.

## :hammer_and_wrench: Helper Functions

All helper functions live in [src/cmrlab/utils/substitution.py](src/cmrlab/utils/substitution.py) and return strongly typed results.

### substitute_text

```python
from cmrlab.utils.substitution import substitute_text

result = substitute_text(content, context)
if result.has_unresolved():
    for variable in result.unresolved_variables:
        console.print(f"[bold red]Missing:[/bold red] {variable.raw}")
        raise typer.Exit(1)
```

Use `SubstitutionResult` to access counts, the substituted payload, or the list of unresolved variables before writing changes.

### substitute_text_with_changes

```python
from cmrlab.utils.substitution import substitute_text_with_changes

result, changes = substitute_text_with_changes(content, context)
for change in changes:
    console.print(
        f"{change.line_number}: {change.before} -> {change.after}"
    )
```

Enable this when you need per-variable diffs (e.g., dry-run preview mode) without rewriting preview logic.

### preview_substitution

```python
from cmrlab.utils.substitution import preview_substitution

preview = preview_substitution(file_path, content, context)
if preview.would_modify():
    console.print(f":sparkles: {file_path} would change {preview.total_changes} times")
```

`SubstitutionPreview` aggregates the change list and unresolved variables so the CLI can render tables or diff views without mutating disk content.

### validate_text

```python
from cmrlab.utils.substitution import validate_text

validation = validate_text(content, context, file_path=file_path)
if not validation.valid:
    console.print(f"[bold red]Unresolved vars in {file_path}[/bold red]")
    for variable in validation.undefined_variables:
        console.print(f"  - {variable.raw}")
    raise typer.Exit(1)
```

`ValidationResult` feeds the `cmr docs format validate` command and any lint-only workflows where you must block on missing data without writing files.

## :triangular_ruler: CLI Workflow

1. Load configs: `OrgConfig` + optional `RepoConfig` from `.chimera-lab/settings.json` and `.chimera-lab/meta.json`.
1. Build `VariableContext` and honor delimiter overrides from docs defaults.
1. Read each candidate file (READMEs, `.github` docs, templates, etc.).
1. Call the appropriate helper:
   - `preview_substitution` for `cmr docs format preview` (dry-run).
   - `substitute_text_with_changes` for apply flows (write and log diffs).
   - `validate_text` for lint-only operations.
1. Abort writes if `result.has_unresolved()` or `result.has_errors()` returns `True` unless the user passes an explicit `--allow-unresolved` override (follow CLI guidelines when adding such flags).
1. Summarize counts using `result.variables_found`, `variables_resolved`, and `variables_unresolved` so output stays consistent across commands.

Future command groups (templates, scaffolds, repo init) should import the same helpers rather than reimplementing substitution logic. This ensures they benefit from format handling, per-variable stats, and shared error messaging.

## :warning: Error Handling & Validation

- Invalid syntax (e.g., `{bad}`) raises an internal error string recorded inside `SubstitutionResult.errors`. Fail fast and surface the message to the user.
- Unresolved variables stay attached to the result so CLI commands can print helpful guidance, such as which config field is missing.
- `ValidationResult.get_undefined_paths()` returns a deduplicated set like `org.contact_email`, making it easy to point users at the JSON that needs updating.
- Always exit with `typer.Exit(1)` when unresolved variables remain unless the command is explicitly in preview mode.

## :mag_right: Troubleshooting Tips

- **Delimiter mismatches**: Ensure `docs.variable_prefix` and `docs.variable_suffix` in org config match the actual file syntax. Otherwise no variables will be detected.
- **Missing config fields**: Run `cmr config org init` or `cmr config repo init` to regenerate config scaffolds, then update the fields referenced by unresolved variables.
- **Environment variables**: Populate `CHIMERA_LAB_CLI_ORG_PATH`, tokens, or other env values before running substitution if you rely on `{env.*}` scopes.
- **Case sensitivity**: Formatting directives are lowercase (e.g., `:upper`). Incorrect casing falls back to `raw` and logs an error.
- **Bulk operations**: When processing multiple files, collect unresolved variables per file to help identify whether the issue is file-specific or configuration-wide.

## :books: Reference Models

Core models live in [src/cmrlab/types/variables.py](src/cmrlab/types/variables.py):

- `Variable` parses raw tokens into `scope`, `path`, `format`, and optional defaults.
- `VariableContext` flattens configs, injects env data, and exposes `get_regex_pattern()` plus `resolve()`.
- `SubstitutionResult`, `SubstitutionChange`, and `SubstitutionPreview` capture mutation stats and diff data.
- `ValidationResult` powers lint-only flows and exposes helper methods for undefined paths.

Helper wrappers live in [src/cmrlab/utils/substitution.py](src/cmrlab/utils/substitution.py) and should be treated as the single integration point for future commands.
