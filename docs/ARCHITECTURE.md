# :file_folder: Architecture

## :book: Table of Contents

- [:file_folder: Architecture](./#file_folder-architecture)
  - [:telescope: Overview](./#telescope-overview)
  - [:triangular_ruler: Technologies](./#triangular_ruler-technologies)
  - [:building_construction: Structure](./#building_construction-structure)
  - [:jigsaw: Components](./#jigsaw-components)
  - [:books: References](./#books-references)

## :telescope: Overview

<!-- <llm prompt="Architecture.Overview" applied> -->

`chimera-lab-cli` is structured as a layered TypeScript monorepo that separates command orchestration, shared parsing primitives, document discovery, validation, service logic, and extensibility. The architecture is intentionally modular so repository automation features can grow without collapsing command code, document rules, and backend integrations into a single package.

At runtime, the `cmr` CLI assembles command groups, loads extensions, and delegates most real work to shared packages. This keeps the entrypoint thin while allowing markdown processing, configuration resolution, GitHub integration, and template workflows to remain reusable across commands.

<!-- </llm> -->

## :triangular_ruler: Technologies

<!-- <llm prompt="Architecture.Technologies" applied> -->

The repository targets Node.js 20+ and uses strict TypeScript with ESM (`NodeNext`) across all workspace packages. Package management and workspace orchestration are handled with `pnpm`.

The command layer is built on Commander.js, with Chalk and Ora providing terminal formatting and progress feedback. Validation and schema boundaries rely on Zod, markdown processing uses `markdown-it`, `remark`, `remark-gfm`, `remark-parse`, `remark-stringify`, and `markdownlint`, and Git operations are handled through `simple-git`. Testing uses Vitest, while ESLint and Prettier enforce code quality and formatting.

<!-- </llm> -->

## :building_construction: Structure

<!-- <llm prompt="Architecture.Structure" applied> -->

The monorepo is organized around package boundaries with distinct responsibilities.

`@chimera-lab/cli` is the user-facing orchestration layer: it defines the `cmr` entrypoint, registers command groups, and wires subcommands such as `org`, `repo`, `docs`, `config`, `project`, `topic`, and utility commands. `@chimera-lab/core` contains shared types, AST and directive utilities, repository-type definitions, and low-level helpers used everywhere else.

`@chimera-lab/documents` is responsible for discovering and loading document assets such as agents, prompts, skills, knowledge files, and related references. `@chimera-lab/rules` contains document validation and auto-fix logic. `@chimera-lab/services` provides the higher-level operational layer, including config resolution, directive resolvers, path and git helpers, template logic, rendering, and GitHub backends. `@chimera-lab/registry` adds a controlled extension point so additional commands and behaviors can be registered without changing the core entrypoint directly.

<!-- </llm> -->

## :jigsaw: Components

<!-- <llm prompt="Architecture.Components" applied> -->

The main architectural components map closely to the package structure.

- **CLI command surface**: the `packages/cli/src/commands/` modules define command groups and translate user input into service calls.
- **Core parsing and typing**: `packages/core/src/` provides the foundational models for directives, headers, repository types, and markdown-aware processing.
- **Document discovery**: `packages/documents/src/` loads and classifies repository documentation assets.
- **Validation engine**: `packages/rules/src/` supplies processors, rule factories, and individual rules that enforce document structure, typed headers, formatting, and template constraints.
- **Service layer**: `packages/services/src/` implements the operational behavior behind the CLI, including rendering pipelines, config services, GitHub integration, repository discovery, metadata handling, and template synchronization.
- **Extension registry**: `packages/registry/src/` provides a unified place for pending commands and extensibility hooks.

Together these components support the central workflow of the project: discover repository context, resolve configuration, process and validate documents, and expose the results through a consistent CLI.

<!-- </llm> -->

## :books: References

- [:page_facing_up: ../../README.md](../../README.md)
- [:page_facing_up: STRUCTURE.md](STRUCTURE.md)
- [:page_facing_up: ORGANIZATION.md](ORGANIZATION.md)
- [:page_facing_up: ROADMAP.md](ROADMAP.md)
- [:page_facing_up: knowledge/repository.knowledge.md](knowledge/repository.knowledge.md)
- [:page_facing_up: knowledge/validating.knowledge.md](knowledge/validating.knowledge.md)
