# :file_folder: <!-- <var key="repo.name" applied> -->chimera-lab-cli.app<!-- </var> -->

<!-- <badges name="brand" applied> -->

[![chimera-lab Free to Experiment](https://img.shields.io/badge/chimera--lab-Free_to_Experiment-6e40c9?style=flat-square)](https://github.com/chimera-lab)

<!-- </badges> -->

<!-- <badges name="license,last-commit,issues,stars" layout="inline" applied> -->

[![License](https://img.shields.io/github/license/chimera-lab/chimera-lab-cli.app?style=flat-square)](LICENSE) [![Last commit](https://img.shields.io/github/last-commit/chimera-lab/chimera-lab-cli.app?style=flat-square)](https://github.com/chimera-lab/chimera-lab-cli.app/commits) [![Issues](https://img.shields.io/github/issues/chimera-lab/chimera-lab-cli.app?style=flat-square)](https://github.com/chimera-lab/chimera-lab-cli.app/issues) [![Stars](https://img.shields.io/github/stars/chimera-lab/chimera-lab-cli.app?style=flat-square)](https://github.com/chimera-lab/chimera-lab-cli.app/stargazers)

<!-- </badges> -->

## :book: Table of Contents

- [:file_folder: <!-- <var key="repo.name" applied> -->chimera-lab-cli.app<!-- </var> -->](./#file_folder-var-keyreponame-applied-chimera-lab-cliapp-var)
  - [:telescope: Overview](./#telescope-overview)
  - [:clipboard: Requirements](./#clipboard-requirements)
  - [:inbox_tray: Installation](./#inbox_tray-installation)
  - [:keyboard: Usage](./#keyboard-usage)
  - [:books: References](./#books-references)

## :telescope: Overview

<!-- <llm prompt="Overview" applied> -->

`chimera-lab-cli` is a TypeScript monorepo CLI for managing chimera-lab organizations, repositories, documentation, templates, and automation workflows from a single command surface.

It combines repository discovery, markdown validation and rendering, template synchronization, submodule-aware workspace navigation, and GitHub resource management through grouped commands such as `org`, `repo`, `docs`, `config`, and supporting utilities.

<!-- </llm> -->

## :clipboard: Requirements

<!-- <llm prompt="Requirements" applied> -->

- Node.js 20 or later
- `pnpm` for workspace dependency management and builds
- Git for repository and submodule operations
- GitHub CLI authentication with `gh auth login` for commands that interact with issues, labels, milestones, and other GitHub-backed resources

<!-- </llm> -->

## :inbox_tray: Installation

<!-- <llm prompt="Installation" applied> -->

Clone the repository, install workspace dependencies, and build the packages:

```bash
git clone <repository-url>
cd chimera-lab-cli.app
pnpm install
pnpm build
```

For development, you can run the CLI directly from source with `pnpm cli:dev -- <command>`. Building also produces the `cmr` entrypoint in `packages/cli/dist/`.

<!-- </llm> -->

## :keyboard: Usage

<!-- <llm prompt="Usage" applied> -->

Use `cmr --help` to inspect the full command tree, then work from the command group that matches your task.

Typical entry points include `cmr org` for repository discovery, `cmr repo` for repository lifecycle and GitHub resources, `cmr docs` for validation, fixing, and rendering, and `cmr config` for environment and backend checks.

```bash
pnpm cli:dev -- --help
pnpm cli:dev -- org list
pnpm cli:dev -- repo info
pnpm cli:dev -- docs list
pnpm cli:dev -- docs render --apply
pnpm cli:dev -- repo issues list
```

Run repo-scoped commands from inside a configured repository so local metadata and path resolution can be detected correctly.

<!-- </llm> -->

## :books: References

- [:page_facing_up: CODE\_OF\_CONDUCT.md](CODE_OF_CONDUCT.md)
- [:page_facing_up: CONTRIBUTING.md](CONTRIBUTING.md)
- [:page_facing_up: SECURITY.md](SECURITY.md)
- [:page_facing_up: ./docs/STRUCTURE.md](./docs/STRUCTURE.md)
- [:page_facing_up: ./docs/ORGANIZATION.md](./docs/ORGANIZATION.md)
