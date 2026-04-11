# :file_folder: Copilot Instructions - chimera-lab-cli

## :book: Table of Contents

- [:file_folder: Copilot Instructions - chimera-lab-cli](./#file_folder-copilot-instructions---chimera-lab-cli)
  - [:book: Table of Contents](./#book-table-of-contents)
  - [:clipboard: Project Overview](./#clipboard-project-overview)
  - [:book: Tech Stack](./#book-tech-stack)
  - [:file_folder: Project Structure](./#file_folder-project-structure)
  - [:building_construction: Architecture Patterns](./#building_construction-architecture-patterns)
  - [:book: Code Conventions](./#book-code-conventions)
  - [:book: Command Groups](./#book-command-groups)
  - [:hammer_and_wrench: Development Workflow](./#hammer_and_wrench-development-workflow)
  - [:book: Best Practices](./#book-best-practices)
  - [:book: Commit Message Convention](./#book-commit-message-convention)

## :clipboard: Project Overview

**chimera-lab-cli** is a TypeScript monorepo CLI for managing chimera-lab organizations, repositories, documentation, templates, and automation rules.

**Primary Purpose**:

- Discover and manage repositories across chimera-lab organizations
- Manage GitHub issues, milestones, and labels via pluggable backends
- Validate and fix markdown-based documentation with AST rules
- Apply templates and enforce organizational rules
- Navigate complex repository hierarchies with submodules

**Development Status**: Pre-release (v0.5.0). **No backward compatibility guarantees** during active development. Remove transitional compatibility code as soon as it is safe and explicit.

## :book: Tech Stack

- **Runtime**: Node.js 20+
- **Language**: TypeScript (strict type checking, ESM)
- **CLI Framework**: Commander.js
- **Output Formatting**: Chalk + Ora + custom console helpers
- **Validation**: Zod
- **Markdown Parsing**: markdown-it + YAML frontmatter parsing
- **Workspace Management**: pnpm workspaces
- **Testing**: Vitest
- **Lint/Format**: ESLint + Prettier

## :file_folder: Project Structure

```text
packages/
├── cli/        # CLI entrypoint and command implementations
├── core/       # Shared types, AST parsing, utility primitives
├── documents/  # Discovery and loading for agent/knowledge/prompt/skill docs
├── rules/      # Validation rules and processing engine
└── services/   # Business services (config, path, github, templates, context)
```

## :building_construction: Architecture Patterns

### :building_construction: Monorepo Boundaries

- `@chimera-lab/cli`: command orchestration layer
- `@chimera-lab/services`: reusable domain services
- `@chimera-lab/core`: shared types + AST + low-level utils
- `@chimera-lab/rules`: validation/fixing logic
- `@chimera-lab/documents`: document discovery/loaders

### :building_construction: GitHub Backend Abstraction

Use the backend factory instead of directly calling GitHub API logic:

```ts
import { getGitHubBackend } from "@chimera-lab/services";

const backend = await getGitHubBackend(repoPath);
const issues = await backend.listIssues({ state: "open" });
```

Selection order:

1. `CHIMERA_LAB_GITHUB_BACKEND=cli|api`
2. GitHub CLI (`gh`) if available/authenticated
3. Token fallback (`CHIMERA_LAB_CLI_GITHUB_API`)
4. Fail with actionable error

### :building_construction: Markdown AST Architecture

Prefer AST-based parsing and typed models in `@chimera-lab/core/ast` and `@chimera-lab/core/types` instead of ad-hoc regex parsing.

## :book: Code Conventions

### :book: Command Structure

- Keep commands thin and delegate logic to services.
- Parse/validate inputs early.
- Use consistent output helpers from `packages/cli/src/utils/console.ts`.
- Return actionable errors and avoid generic `Error` where custom classes/unions are available.

```ts
import { Command } from "commander";
import { output } from "../utils/console.js";

export const exampleCommand = new Command("example")
  .description("Example command")
  .action(async () => {
    try {
      output.success("Operation completed");
    } catch (error) {
      output.error(String(error));
      process.exit(1);
    }
  });
```

### :book: Type Safety (Required)

- Add explicit types for public functions.
- Prefer `z.infer<typeof Schema>` over manual duplicated interfaces.
- Avoid broad casts (`as Record<string, unknown>`) unless followed by runtime validation.
- Validate all JSON/YAML boundaries with Zod schemas.

### :book: Error Handling

- Prefer domain-specific errors (or structured error unions) in services.
- Include context in failure messages (path, operation, backend).
- In command layer, map service errors to user-facing messages.

## :book: Command Groups

Current top-level and nested structure (v0.5.0):

- `cmr org`
- `cmr repo`
  - `cmr repo issues`
  - `cmr repo labels`
  - `cmr repo milestones`
- `cmr submodules`
- `cmr docs`
  - `cmr docs agents`
  - `cmr docs knowledge`
  - `cmr docs prompts`
  - `cmr docs skills`
- `cmr config`
- `cmr utils`
- `cmr wd`
- `cmr ls`
- `cmr cd`

## :hammer_and_wrench: Development Workflow

### :hammer_and_wrench: Setup

```bash
pnpm install
pnpm build
pnpm typecheck
pnpm test
```

### :hammer_and_wrench: Adding or Refactoring Commands

1. Implement command wiring in `packages/cli/src/commands/`.
2. Extract reusable logic into `packages/services/src/`.
3. Keep shared types in `packages/core/src/types/`.
4. Reuse output helpers and avoid duplicate command flow.
5. Validate with `pnpm typecheck && pnpm test`.

## :book: Best Practices

### :book: DO

- Keep package boundaries clean.
- Prefer service reuse over copy/paste across commands.
- Validate external inputs (files, env, API responses).
- Keep changelog and docs aligned with command behavior.
- Remove temporary backward compatibility once migration boundary is explicit.

### :book: DON'T

- Hardcode organization/repository paths.
- Bypass schemas at I/O boundaries.
- Introduce fallback aliases without deprecation/removal plan.
- Add new command logic directly in giant command files when it belongs in services.

## :book: Commit Message Convention

```text
<type>: <description>

feat: add docs skills command support
fix: tighten config resolver schema validation
docs: update copilot instructions for TypeScript architecture
chore: bump version to v0.6.0
refactor: extract issue collection service
test: add parser and path resolver coverage
```
