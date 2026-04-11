# :file_folder: chimera-lab-cli

CLI for managing chimera-lab organizations, repositories, and documentation.

## :book: Table of Contents

- [:file\_folder: chimera-lab-cli](./#file_folder-chimera-lab-cli)
  - [:book: Table of Contents](./#book-table-of-contents)
  - [:telescope: Overview](./#telescope-overview)
  - [:inbox_tray: Installation](./#inbox_tray-installation)
  - [:construction: Migration Guide (v1 Config)](./#construction-migration-guide-v1-config)
  - [:rocket: Usage](./#rocket-usage)
  - [:building_construction: Architecture](./#building_construction-architecture)
  - [:books: References](./#books-references)
  - [:scroll: License](./#scroll-license)

## :telescope: Overview

**chimera-lab-cli** is a TypeScript CLI tool for managing chimera-lab organizations, repositories, documentation, templates, and automation rules. It provides a unified interface to work with multi-repository projects organized by semantic suffixes.

The project is structured as a pnpm monorepo with shared packages that can be consumed by:

- **CLI** (`@chimera-lab/cli`) - The command-line interface
- **Web App** - Document presentation and validation UI
- **VS Code Extension** - Editor integration for rules and documentation

## :inbox_tray: Installation

```bash
# Clone the repository
git clone https://github.com/chimera-lab/chimera-lab-cli.git
cd chimera-lab-cli

# Use Node.js 20+
nvm use 20

# Install dependencies
pnpm install

# Build all packages
pnpm -r build

# Run the CLI
node packages/cli/dist/index.js --help
```

## :construction: Migration Guide (v1 Config)

Recent hardening removed transitional backward compatibility paths from the Python to TypeScript refactor.

Before using config migration and resolver commands, ensure your repository config files are already version 1.

### Required

1. Set `version: 1` in:
   - `.chimera-lab/settings.json`
   - `.chimera-lab/meta.json`
2. Use `template` in `.chimera-lab/org.json`.

### No Longer Supported

- Automatic v0 to v1 migration for settings and metadata files.
- Legacy organization fallback field `defaultTemplate` in resolver behavior.

### Example

```json
{
  "version": 1,
  "template": "repository.template"
}
```

## :rocket: Usage

```bash
# List markdown files
cmr docs list

# Validate documentation
cmr docs check

# Fix documentation issues
cmr docs fix

# List validation rules
cmr config rules

# Show organization repositories
cmr org list

# Show repository info
cmr repo info
```

## :building_construction: Architecture

```text
packages/
├── core/        # Shared types, AST parsing, utilities
├── rules/       # Validation rules for markdown
├── documents/   # Document loaders (agents, knowledge, prompts)
├── services/    # Business logic (org discovery, GitHub, git)
└── cli/         # Commander.js CLI application
```

## :books: References

- [:page_facing_up: CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [:page_facing_up: CONTRIBUTING.md](CONTRIBUTING.md)
- [:page_facing_up: SECURITY.md](SECURITY.md)
- [:page_facing_up: ./docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) - Technical Architecture
- [:page_facing_up: ./docs/ORGANIZATION.md](./docs/ORGANIZATION.md) - Managing entity

## :scroll: License

Licensed under the terms specified in [:link: LICENSE](LICENSE).
