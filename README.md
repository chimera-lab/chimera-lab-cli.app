# :file\_folder: chimera-lab-cli

CLI for managing chimera-lab organizations, repositories, and documentation.

## :book: Table of Contents

- [:file\_folder: chimera-lab-cli](./#file_folder-chimera-lab-cli)
  - [:telescope: Overview](./#telescope-overview)
  - [:clipboard: Requirements](./#clipboard-requirements)
  - [:inbox\_tray: Installation](./#inbox_tray-installation)
  - [:keyboard: Usage](./#keyboard-usage)
  - [:building\_construction: Structure](./#building_construction-structure)
  - [:books: References](./#books-references)
  - [:scroll: License](./#scroll-license)

## :telescope: Overview

**chimera-lab-cli** is a TypeScript CLI tool for managing chimera-lab organizations, repositories, documentation, templates, and automation rules. It provides a unified interface to work with multi-repository projects organized by semantic suffixes.

chimera-lab-cli is not tied to the chimera-lab organization — it works with any multi-repository GitHub organization that adopts the semantic suffix convention and template system.

The project is structured as a pnpm monorepo with shared packages that can be consumed by:

- **CLI** (`@chimera-lab/cli`) - The command-line interface
- **Web App** - Document presentation and validation UI
- **VS Code Extension** - Editor integration for rules and documentation

## :clipboard: Requirements

- Node.js 20+
- pnpm (for development) or npm (for global install)
- Git

## :inbox\_tray: Installation

**Global install** (recommended for users):

```bash
npm i -g @chimera-lab/cli
cmr --help
```

**From source** (for development):

```bash
git clone https://github.com/chimera-lab/chimera-lab-cli.git
cd chimera-lab-cli
nvm use 20
pnpm install
pnpm -r build
node packages/cli/dist/index.js --help
```

## :keyboard: Usage

**Documentation**:

```bash
cmr docs list            # List markdown files
cmr docs check           # Validate documentation
cmr docs fix             # Fix auto-fixable issues
cmr docs fix -r toc      # Fix only table of contents
cmr docs render          # Render template variables
cmr docs headers list-typed  # Show available typed headers
```

**Organization**:

```bash
cmr org list             # List organization repositories
cmr org tree             # Show repository hierarchy
```

**Repository**:

```bash
cmr repo init            # Initialize chimera-lab structure
cmr repo status          # Show repository status
cmr repo template diff      # Check template synchronization
cmr repo template update    # Apply template updates
```

**Configuration**:

```bash
cmr config rules         # List validation rules
```

## :building\_construction: Structure

```text
packages/
├── core/        # Shared types, AST parsing, utilities
├── rules/       # Validation rules for markdown
├── documents/   # Document loaders (agents, knowledge, prompts)
├── services/    # Business logic (org discovery, GitHub, git)
└── cli/         # Commander.js CLI application
```

## :books: References

- [:page\_facing\_up: CODE\_OF\_CONDUCT.md](CODE_OF_CONDUCT.md)
- [:page\_facing\_up: CONTRIBUTING.md](CONTRIBUTING.md)
- [:page\_facing\_up: SECURITY.md](SECURITY.md)
- [:page\_facing\_up: ./docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) - Technical Architecture
- [:page\_facing\_up: ./docs/ORGANIZATION.md](./docs/ORGANIZATION.md) - Managing entity

## :scroll: License

Licensed under the terms specified in [:link: LICENSE](LICENSE).

<!-- <cmr cmd="repo.tags[name=chimera-lab-cli.app]" applied> -->

- app
- chimera
- lab
- cli

<!-- </cmr> -->
