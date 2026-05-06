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

### :notebook: [Unreleased] - Template-Type Design Gap & Shell-Quoting Fixes

#### :notebook: Fixed

- `cmr repo labels apply` — `--description` values with spaces no longer split by the shell; `runGh` now uses `spawnSync` with an args array instead of `execSync` with string interpolation.
- `cmr repo milestones apply` — milestone titles with spaces (e.g. `1 - Ideating`) no longer cause "too many arguments" errors; same root-cause fix as labels.
- `cmr repo template status` — `.template` repos no longer show diverged managed files as a yellow warning; divergence is shown as dim info "expected — template source".
- `cmr repo template status` — unresolved placeholder count is suppressed for `.template` repos (pending directives are expected in template skeletons).
- `cmr repo template diff` — `.template` repos no longer exit 1 for outdated managed files; output uses info icons and a note "template source — divergence expected".
- `cmr repo template update` — "Applied" hash now uses `meta.json templateHash` (last CMR upgrade/reset) for git templates, consistent with `template status`; previously used submodule `HEAD`, which diverged when the submodule was updated externally without running `cmr repo template upgrade`.

#### :notebook: Added

- `applied-directives-in-template` rule in `@chimera-lab/rules` — errors on any `applied` attribute found in a directive comment inside a `.template` repo; suggests `cmr docs render clear` to reset. Templates must ship with all directives in pending state.

### :notebook: [Unreleased] - AppRegistry Extensibility

#### :notebook: Added

- `<link>` directive in `@chimera-lab/core` and `@chimera-lab/services` — resolves a var key to a Markdown link `[text](type:value)`; attributes: `link` (var key, required), `type` (URL scheme prefix, optional), `text` (display text or var key, optional), `icon` (emoji prefix, optional). Fixes MD034 bare-URL linting in generated documents.
- `RenderPhase` — added `"link"` phase

#### :notebook: Added

- `AppRegistry.registerDirectiveHandler(entry)` — registers a custom `<cmr>` handler into `defaultRegistry`; users can add `group`/`subcommand` pairs served during `cmr docs render`
- `AppRegistry.registerDataProvider(provider)` — registers a custom `DataProvider` into `defaultDataProviderRegistry`; feeds data into `<list>`/`<table>` layout directives
- `AppRegistry.registerCommand(cmd)` — queues a custom commander `Command`; CLI applies all queued commands to `program` before `program.parse()`, enabling fully custom top-level subcommands from `extensions.js`
- `AppRegistry.getPendingCommands()` — returns queued commands; consumed internally by the CLI entry point
- `RegisteredDirective`, `DirectiveHandler`, `DataProvider`, `CliCommand` types re-exported from `@chimera-lab/registry` — users only need one import

#### :notebook: Changed

- `ConfigSchema` in `@chimera-lab/core` — changed from `.strict()` to `.passthrough()`; unknown fields in `.chimera-lab/config.json` are now ignored instead of causing Zod validation errors, enabling user-defined config fields

### :notebook: [Unreleased] - RepoType Policy System

#### :notebook: Added

- `RenderPhase` union type in `@chimera-lab/core` — names all 9 render phases: `layout`, `badges`, `var`, `code`, `i18n`, `fragment`, `cmr`, `llm`, `toc`
- `RepoTypePolicy` interface in `@chimera-lab/core` — `disabledRules`, `skipRenderPhases`, `isTemplateSource`
- `policy` field on `RepoTypeDefinition` — all 9 built-in types carry a policy; `.template` defaults to `{ isTemplateSource: true, disabledRules: ["unresolved-template"], skipRenderPhases: ["llm"] }`
- `resolveRepoTypePolicy(suffix, override?)` in `@chimera-lab/core` — merges built-in policy + user overrides (arrays are additive union, scalars: override wins)
- `_registerPolicyOverride` / `_registerCustomRepoType` internal hooks in `@chimera-lab/core` — consumed by `AppRegistry`
- `repoType?` and `repoTypePolicy?` fields on `DocumentContext` in `@chimera-lab/rules`
- `repoType?` and `policyOverride?` options on `ProcessorOptions` in `@chimera-lab/rules`
- `packages/registry/` — new `@chimera-lab/registry` package with `AppRegistry` class and `registry` singleton
- `AppRegistry.defineRepoType(def)` — register a new type; only `suffix` is required
- `AppRegistry.overrideRepoType(override)` — deep-merge policy/fields onto an existing type; throws with helpful message on unknown suffix
- `AppRegistry.replaceRepoType(def)` — fully replace a type definition
- `AppRegistry.overrideTypePolicy(suffix, policy)` — shorthand for policy-only overrides (most common user operation)
- `AppRegistry.registerRule(RuleClass)` — delegates to `@chimera-lab/rules` `register()`; built-in rules can be replaced by name
- `loadExtensions(repoRoot)` in `@chimera-lab/services` — loads `.chimera-lab/extensions.js` at startup via dynamic `import()`; fails silently if absent, throws clearly on load error

#### :notebook: Changed

- `cmr docs check` and `cmr docs fix` — infer repo type from directory name, pass to `DocumentProcessor`; rules disabled by policy are now filtered before processing
- `cmr docs render` — `skipRenderPhases` from resolved policy gates each phase; `.template` repos skip `llm` phase instead of the previous all-or-nothing `is_template` block
- CLI entry point — wrapped in async IIFE; `loadExtensions(cwd)` called before `program.parse()`

### :notebook: [Unreleased] - Graph Infrastructure

#### :notebook: Added

- `cmr utils graph agents relation` — PlantUML agent relationship diagram generator (port from Python `main`)
- `packages/core/src/graph/plantuml-generator.ts` — PlantUMLGenerator utility
- `packages/core/src/graph/graphviz-generator.ts` — GraphvizGenerator utility (DOT + png/svg render)
- `packages/documents/src/references-parser.ts` — Markdown References section parser
- `graph.agents-relation` CMR directive — reads `docs/diagrams/` for existing diagram files; returns `![alt](path)` image embed (png/svg) or fenced `plantuml` block fallback; `output=json` returns `{ items: [{ name, path, format, agent }] }`; params: `agent`, `format`, `alt`
- `cmr graph agents relation --image-format <png|svg>` — optional render of `.puml` to image via `plantuml` binary after source generation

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
