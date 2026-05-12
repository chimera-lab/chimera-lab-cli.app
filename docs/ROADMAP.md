# :file_folder: Roadmap

## :book: Table of Contents

- [:file_folder: Roadmap](./#file_folder-roadmap)
  - [:telescope: Overview](./#telescope-overview)
  - [:memo: To-Do List](./#memo-to-do-list)
  - [:books: References](./#books-references)

## :telescope: Overview

<!-- <llm prompt="Roadmap.Overview" applied> -->

The current roadmap centers on maturing `chimera-lab-cli` from a working pre-release monorepo into a more complete operations tool for repository discovery, documentation automation, template management, and GitHub-backed maintenance. The command surface is already broad, so the next phase should emphasize consistency, validation depth, and production-ready automation rather than adding commands without reinforcing the existing platform.

Planning should therefore prioritize the supporting layers around the CLI: stronger workflows, clearer package boundaries, richer document and template capabilities, and better release confidence for the growing set of command groups in `cmr`.

<!-- </llm> -->

## :memo: To-Do List

<!-- <llm prompt="Roadmap.ToDoList" applied> -->

1. Stabilize the core command groups by tightening behavior, help output, and validation across `org`, `repo`, `docs`, `config`, and utility commands.
2. Expand package-level test coverage for services, rules, directive resolvers, and command integrations so releases are backed by stronger regression protection.
3. Replace placeholder automation where needed with repository-specific CI and documentation validation workflows that mirror the local development and release checks.
4. Continue refining the documentation pipeline, including render phases, typed-header enforcement, directive handling, and template-safe validation behavior.
5. Improve GitHub integration paths so issue, label, milestone, and backend-selection workflows are easier to configure, inspect, and troubleshoot.
6. Strengthen template and repository-type support by aligning defaults, inheritance, required directives, and generated structure across `.app`, `.project`, `.topic`, `.org`, and related repository forms.
7. Grow the agent, prompt, skill, and knowledge ecosystem under `.github/` and `docs/knowledge/` so automation guidance stays aligned with the CLI's evolving capabilities.
8. Prepare future releases with clearer milestone planning, changelog discipline, and publish-ready verification as the project moves beyond early pre-release iteration.

<!-- </llm> -->

## :books: References

- [:page_facing_up: knowledge/planning.knowledge.md](knowledge/planning.knowledge.md)
- [:page_facing_up: ../CHANGELOG.md](../CHANGELOG.md)
- [:page_facing_up: ../CONTRIBUTING.md](../CONTRIBUTING.md)
- [:page_facing_up: ../README.md](../README.md)
