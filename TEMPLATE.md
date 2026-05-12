# :package: app.template

This repository **is a template** for standalone applications. It extends `repository.template` with application-specific structure and documentation placeholders.

## :book: Table of Contents

- [:package: app.template](./#package-apptemplate)
  - [:telescope: Overview](./#telescope-overview)
  - [:inbox_tray: Installation](./#inbox_tray-installation)
  - [:building_construction: Structure](./#building_construction-structure)
    - [:building_construction: Inherited verbatim from `repository.template`](./#building_construction-inherited-verbatim-from-repositorytemplate)
    - [:building_construction: Extended from `repository.template`](./#building_construction-extended-from-repositorytemplate)
    - [:building_construction: New in `app.template`](./#building_construction-new-in-apptemplate)
  - [:books: References](./#books-references)

## :telescope: Overview

A repository skeleton for **standalone applications** — any deployable process with its own runtime, entry point, and lifecycle. Extends `repository.template` with app-specific LLM prompt context defined in `.chimera-lab/config.json`.

Derived templates specialise further by technology stack (e.g. `typescript_app.template`, `laravel_app.template`).

## :inbox_tray: Installation

```bash
cmr repo init --template app.template <new-app-name>
```

Or use GitHub's "Use this template" button. Updates from this template can be pulled later with:

```bash
cmr repo template upgrade
```

## :building_construction: Structure

### :building_construction: Inherited verbatim from `repository.template`

All root governance files (`LICENSE`, `CHANGELOG.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `AGENTS.md`, `Makefile`), `DEVELOPMENT.md`, all `docs/` files (including `docs/ARCHITECTURE.md` with its `:jigsaw: Components` section), `.github/` baseline, and tooling files (`.editorconfig`, `.gitattributes`, `.gitignore`, `.pre-commit-config.yaml`).

### :building_construction: Extended from `repository.template`

| File                       | Change                                                                                                                                                                                                                                                                                 |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `.chimera-lab/config.json` | Adds `llm.headerPrompts` with app-specific prompt overrides for `Architecture.Overview`, `Architecture.Structure`, `Architecture.Technologies`, `Overview`, `Requirements`, `Installation`, `Usage`, `Technologies`, `Structure.Overview`, `Organization.Overview`, `Roadmap.Overview` |

### :building_construction: New in `app.template`

| File          | Purpose                                                                  |
| ------------- | ------------------------------------------------------------------------ |
| `TEMPLATE.md` | This file — documents the template's purpose and differences from parent |

## :books: References

- Parent template: [:page_facing_up: repository.template](https://github.com/chimera-lab/repository.template)
- Derived templates:
  - [:page_facing_up: typescript\_app.template](https://github.com/chimera-lab/typescript_app.template) — TypeScript/Node.js apps
  - [:page_facing_up: laravel\_app.template](https://github.com/chimera-lab/laravel_app.template) — Laravel PHP apps
- [:page_facing_up: AGENTS.md](AGENTS.md) - Agent orchestration model
- [:page_facing_up: docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - Architectural overview
