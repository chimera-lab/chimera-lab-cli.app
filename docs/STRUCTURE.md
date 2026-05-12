# :file_folder: Repository Structure

## :book: Table of Contents

- [:file_folder: Repository Structure](./#file_folder-repository-structure)
  - [:telescope: Overview](./#telescope-overview)
  - [:building_construction: Structure](./#building_construction-structure)
    - [:building_construction: Layer Separation Rules](./#building_construction-layer-separation-rules)
      - [:building_construction: Semantic Header Vocabulary](./#building_construction-semantic-header-vocabulary)
      - [:building_construction: GitHub Automation Structure](./#building_construction-github-automation-structure)
  - [:books: References](./#books-references)

## :telescope: Overview

<!-- <llm prompt="Structure.Overview" applied> -->

This repository is organized as a TypeScript monorepo with a clear split between executable CLI code, shared libraries, repository documentation, and GitHub automation assets. The layout is designed so command wiring, document processing, validation rules, and service integrations evolve independently while still sharing a common configuration and release flow.

At the top level, `packages/` contains the runtime code, `docs/` contains project and knowledge documentation, and `.github/` contains the agent, prompt, skill, issue-template, and workflow definitions that support automation around the repository.

<!-- </llm> -->

## :building_construction: Structure

<!-- <llm prompt="Structure.Structure" applied> -->

The main implementation lives under `packages/`.

- `packages/cli/` contains the `cmr` entrypoint, command groups, and terminal-facing utilities.
- `packages/core/` provides shared types, AST helpers, directive parsing, graph helpers, and repository-type definitions.
- `packages/documents/` handles document discovery, loading, and reference parsing.
- `packages/rules/` contains validation and auto-fix rules for markdown and directive structure.
- `packages/services/` contains higher-level business logic such as config resolution, GitHub backends, directive resolvers, rendering helpers, and template operations.
- `packages/registry/` provides extension registration for app-level integrations.

Outside the code packages, `docs/` holds repository-facing documentation such as architecture, organization, structure, diagrams, metrics, and knowledge modules, while `.github/` groups operational assets such as workflows, issue templates, prompts, skills, and agent definitions.

<!-- </llm> -->

### :building_construction: Layer Separation Rules

<!-- <llm prompt="Structure.LayerSeparation" applied> -->

The repository follows a layered separation model so responsibilities stay predictable.

The CLI package is the orchestration layer: it parses commands, handles user-facing output, and delegates work to services. Shared parsing logic, schemas, typed header registries, and low-level primitives live in `core`. Document discovery belongs in `documents`, validation belongs in `rules`, and reusable operational logic belongs in `services`.

The same separation appears in the documentation automation stack under `.github/`, where prompts activate agents, agents use skills, skills reference knowledge, and documentation is generated or validated from those layers rather than by mixing concerns directly. This keeps both code and documentation workflows composable and easier to reason about.

<!-- </llm> -->

#### :building_construction: Semantic Header Vocabulary

<!-- <llm prompt="Structure.SemanticHeaders" applied> -->

Documentation uses a typed header vocabulary with canonical emoji prefixes so structure can be validated automatically. Common top-level sections include `Overview`, `Requirements`, `Installation`, `Usage`, `Structure`, `Tools`, `Guides`, and `References`, and child sections inherit or enforce emoji rules based on their parent section.

This vocabulary is not just stylistic. It is part of the repository's validation model: typed headers are checked against a registry, variable header forms such as `Step: <description>` are recognized explicitly, and header placement rules help keep documents consistent across repository types and templates.

<!-- </llm> -->

#### :building_construction: GitHub Automation Structure

<!-- <llm prompt="Structure.GitHubAutomation" applied> -->

GitHub automation is grouped under `.github/` by function.

- `.github/workflows/` contains CI, pre-commit, and release workflows.
- `.github/ISSUE_TEMPLATE/` defines structured issue templates for bug reports, features, maintenance, performance, security, and documentation work.
- `.github/agents/`, `.github/prompts/`, and `.github/skills/` define the repository's agent ecosystem used by Copilot-oriented workflows.
- `.github/copilot-instructions.md` provides repository-specific guidance for automation and coding tasks.

In this repository, the release workflow is the most concrete operational pipeline: it installs dependencies, runs lint, format checks, build, type checks, and tests, then publishes packages and creates a GitHub release for version tags.

<!-- </llm> -->

## :books: References

<!-- <llm prompt="Structure.References" applied> -->

- `../README.md` for the repository overview and primary command surface
- `ARCHITECTURE.md` for package responsibilities and system composition
- `ORGANIZATION.md` for the broader organizational layout around this repository
- `.github/workflows/` for CI, pre-commit, and release automation
- `.github/agents/`, `.github/prompts/`, and `.github/skills/` for the automation and agent structure
- `packages/core/src/types/repo-type-registry.ts` for repository-type and render-phase conventions
- `packages/rules/src/rules/` for the rules that enforce header, layout, and document structure

<!-- </llm> -->
