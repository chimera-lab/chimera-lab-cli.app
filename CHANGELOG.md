# :file\_folder: Changelog

## :book: Table of Contents

- [:file\_folder: Changelog](./#file_folder-changelog)
  - [:notebook: Notes](./#notebook-notes)
    - [:notebook: v0.0.2 - AI Usage](./#notebook-v002-ai-usage)
    - [:notebook: v0.0.1 - TypeScript Refactor Hardening](./#notebook-v001-typescript-refactor-hardening)
      - [:notebook: Added](./#notebook-added)
      - [:notebook: Changed](./#notebook-changed)
      - [:notebook: Removed (Breaking)](./#notebook-removed-breaking)
      - [:notebook: Migration Notes](./#notebook-migration-notes)
    - [:notebook: v0.0.0 - Chimera-LAB Foundation](./#notebook-v000-chimera-lab-foundation)

## :notebook: Notes

### :notebook: [Unreleased] - Graph Infrastructure

#### :notebook: Added

- `cmr utils graph agents relation` — PlantUML agent relationship diagram generator (port from Python `main`)
- `packages/core/src/graph/plantuml-generator.ts` — PlantUMLGenerator utility
- `packages/core/src/graph/graphviz-generator.ts` — GraphvizGenerator utility (DOT + png/svg render)
- `packages/documents/src/references-parser.ts` — Markdown References section parser

#### :notebook: Changed

- `cmr utils graph template relation` — added `--format` (dot/png/svg) and `--output-file` options
- `cmr utils graph repo hierarchy` — added recursive tree, `--filter`, `--format`, `--output-file`
- `cmr utils graph docs structure` — now lists actual markdown files by directory (not doc-type counts)
- `cmr utils graph agents structure` — now lists actual `.agent.md` files

### :notebook: [Unreleased] - VarResolver Refactor

#### :notebook: Changed

- `resolveRenderVariables` reduced from ~150 lines to 25 lines — delegates to new `VarResolver` class
- `docs show` now uses `ConfigResolver` for display colours instead of accessing `SettingsService.getDisplayColors()` directly
- Shared utilities `asRecord`, `singleLine`, `isMissingValue` extracted to `@chimera-lab/core` — previously duplicated across services and CLI
- `metadata-fields.ts` and `settings-fields.ts`: all `any` and unsafe casts replaced with typed accessors and `satisfies` constraints
- Legacy `vars` format (`Record<string,string>` in `config.json`) normalised to `VarDefinition[]` on load — no longer handled as a special case downstream

#### :notebook: Added

- `VarResolver` class in `@chimera-lab/services` — single typed class for all template variable resolution with clear 9-step priority chain
- `vars` field added to `EffectiveConfig` and `ConfigTrace` in `ConfigResolver` — org-level vars now properly merged with repo vars
- `parseGitHubRemote` exported from `@chimera-lab/services`

### :notebook: v0.1.0 - Badges Directive

#### :notebook: Added

- `<badges>` directive — render shields.io badge markdown from badge definitions stored in `.chimera-lab/config.json` (`badges` array).
- `BadgeDefinitionSchema` + `BadgeDefinition` type in `@chimera-lab/core` (`packages/core/src/types/config.ts`).
- `BadgesDirective` interface, `findBadgesDirectives`, and `findPendingBadgesDirectives` in `@chimera-lab/core`.
- `BadgesNode` in the core AST (`packages/core/src/directives/ast.ts`).
- `BadgesResolver` in `@chimera-lab/services` — builds shields.io URLs via string encoding (no external runtime dep).
- Badges rendering phase in `cmr docs render` (runs before `vars`); skippable with `--skip badges`.
- `cmr docs clear --types badges` support.
- `unresolved-template` rule now recognises pending `<badges>` directives.
- Knowledge file: `docs/knowledge/badges-directive.knowledge.md`.

### :notebook: v0.0.2 - Added

#### :notebook: Added

- `cmr docs render --output` — Print rendered content to stdout instead of writing to files (mirrors `render clear --output`).

### :notebook: v0.0.2 - AI Usage

AI may be used for non-critical tasks (documentation, wording, abstract planning) and, when appropriate, to generate initial code scaffolding.

Any AI-generated output is treated strictly as a starting point and is always carefully reviewed, modified, and validated by a human to enhance development productivity.

System design, architecture, core logic, and final implementation decisions remain fully human-driven.

### :notebook: v0.0.1 - TypeScript Refactor Hardening

#### :notebook: Added

- Initial automated tests for:
  - core markdown parser
  - services config resolver
  - cli submodule utility helpers
- Audit reports for Python(main) to TypeScript command and output parity in `docs/audit/`.

#### :notebook: Changed

- Refactored milestones command orchestration into `MilestonesService`.
- Extracted shared repository data I/O helpers used by issues and labels workflows.
- Reduced repeated command failure patterns by adding shared exit helpers in CLI console utilities.
- Hardened YAML/frontmatter parsing with schema validation in core/documents loaders.

#### :notebook: Removed (Breaking)

- Permissive org config parsing in resolver (`passthrough`) was replaced with strict schema handling.
- Automatic config migration from version 0 to 1 for `.chimera-lab/settings.json` and `.chimera-lab/meta.json` was removed.

#### :notebook: Migration Notes

- Ensure `.chimera-lab/settings.json` and `.chimera-lab/meta.json` use `version: 1`.
- Move any organization template default to the `template` field in organization `.chimera-lab/settings.json`.

### :notebook: v0.0.0 - Chimera-LAB Foundation

All repositories adhere to the architectural principles and standards defined by the Chimera-LAB organization.

These guidelines govern system architecture, structural conventions, and quality practices, serving as the baseline for all projects under this organization.

Visit [:globe\_with\_meridians: chimera-lab.com](https://www.chimera-lab.com/)
