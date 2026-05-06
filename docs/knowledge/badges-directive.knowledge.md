---
name: badges-directive
description: Knowledge for the badges directive in the cmr documentation rendering pipeline
---

# :file_folder: Badges Directive Knowledge

## :book: Table of Contents

- [:file_folder: Badges Directive Knowledge](./#file_folder-badges-directive-knowledge)
  - [:telescope: Overview](./#telescope-overview)
  - [:world_map: Guides](./#world_map-guides)
    - [:world_map: Directive Syntax](./#world_map-directive-syntax)
    - [:world_map: Config Structure](./#world_map-config-structure)
    - [:world_map: Field Reference](./#world_map-field-reference)
    - [:world_map: URL Encoding](./#world_map-url-encoding)
    - [:world_map: Rendering Phase](./#world_map-rendering-phase)
    - [:world_map: Org and Repo Inheritance](./#world_map-org-and-repo-inheritance)
    - [:world_map: Practical Example](./#world_map-practical-example)
  - [:books: References](./#books-references)

## :telescope: Overview

The `<badges>` directive embeds shields.io badge images into markdown documents during the `cmr docs render` pipeline. Badges are defined once in `.chimera-lab/config.json` and referenced by name in any document. The directive resolves before the `vars` pass — making it the earliest rendering phase.

## :world_map: Guides

### :world_map: Directive Syntax

Unapplied (pending render):

```markdown
<!-- <badges provider="shields.io" name="version"> --><!-- </badges> -->
<!-- <badges provider="shields.io" name="version,license,build"> --><!-- </badges> -->
```

Applied (after render):

```markdown
<!-- <badges provider="shields.io" name="version" applied> -->[![version 1.0.0](https://img.shields.io/badge/version-1.0.0-blue)](https://github.com/org/repo/releases)<!-- </badges> -->
```

- `provider` must be `"shields.io"`.
- `name` is a single badge key or a comma-separated list.
- Multiple names are resolved in comma order and joined with a single space.
- The `applied` attribute is added automatically after rendering; do not add it manually.

### :world_map: Config Structure

Badges are declared under the `badges` array in `.chimera-lab/config.json`:

```json
{
  "badges": [
    {
      "name": "version",
      "provider": "shields.io",
      "label": "version",
      "message": "1.0.0",
      "color": "blue",
      "style": "flat",
      "link": "https://github.com/org/repo/releases",
      "alt": "Latest release"
    },
    {
      "name": "license",
      "provider": "shields.io",
      "label": "license",
      "message": "MIT",
      "color": "green",
      "link": "LICENSE"
    }
  ]
}
```

### :world_map: Field Reference

`BadgeDefinition` fields:

| Field | Required | Description |
|---|---|---|
| `name` | ✓ | Key matched by the directive `name="…"` attribute |
| `provider` | ✓ | Badge provider; only `"shields.io"` is supported |
| `message` | ✓ | Right-side badge text |
| `label` | optional | Left-side badge text |
| `color` | optional | Hex (without `#`) or a shields.io named color; default: `blue` |
| `style` | optional | `flat`, `flat-square`, `plastic`, `for-the-badge`, `social` |
| `link` | optional | URL or relative path wrapping the badge image |
| `alt` | optional | Image alt text; default: `"{label} {message}"` or `"{message}"` |

### :world_map: URL Encoding

Shields.io URL formula:

```text
https://img.shields.io/badge/{label}-{message}-{color}?style={style}
```

Special character encoding rules applied to `label`, `message`, and `color` segments:

| Character | Encoded as |
|---|---|
| space | `_` |
| hyphen (`-`) | `--` |
| underscore (`_`) | `__` |

### :world_map: Rendering Phase

- The `badges` directive is resolved in the **first rendering pass**, before `vars`.
- Skip badges during render: `cmr docs render --skip badges`
- Clear applied badges from documents: `cmr docs clear --types badges`

### :world_map: Org and Repo Inheritance

Badges defined at the organization level in the org config are inherited by all repositories via the `ConfigSchema.partial()` mechanism — the same pattern used by `vars`. Repository-level config can add or override individual badge definitions. Org-defined badge names are available to repo directives without duplication.

### :world_map: Practical Example

Config (`.chimera-lab/config.json`):

```json
{
  "badges": [
    {
      "name": "build",
      "provider": "shields.io",
      "label": "build",
      "message": "passing",
      "color": "brightgreen",
      "style": "flat",
      "link": "https://github.com/org/repo/actions"
    }
  ]
}
```

Document before render:

```markdown
<!-- <badges provider="shields.io" name="build"> --><!-- </badges> -->
```

Document after `cmr docs render`:

```markdown
<!-- <badges provider="shields.io" name="build" applied> -->[![build passing](https://img.shields.io/badge/build-passing-brightgreen?style=flat)](https://github.com/org/repo/actions)<!-- </badges> -->
```

## :books: References

- [:page_facing_up: ../../README.md](../../README.md)
- [:page_facing_up: ../STRUCTURE.md](../STRUCTURE.md)
- [:page_facing_up: ./cmr.knowledge.md](./cmr.knowledge.md)
