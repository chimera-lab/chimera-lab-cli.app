# :file_folder: Development Environment Setup

## :book: Table of Contents

- [:file_folder: Development Environment Setup](./#file_folder-development-environment-setup)
  - [:clipboard: Requirements](./#clipboard-requirements)
  - [:inbox_tray: Installation](./#inbox_tray-installation)
    - [:inbox_tray: Clone the repository](./#inbox_tray-clone-the-repository)
    - [:inbox_tray: Create development environment](./#inbox_tray-create-development-environment)
    - [:inbox_tray: Install dependencies](./#inbox_tray-install-dependencies)
    - [:inbox_tray: Install pre-commit hooks (optional but recommended)](./#inbox_tray-install-pre-commit-hooks-optional-but-recommended)
  - [:keyboard: Usage](./#keyboard-usage)
  - [:toolbox: Tools](./#toolbox-tools)
    - [:toolbox: Running Tests](./#toolbox-running-tests)
    - [:toolbox: Code Quality](./#toolbox-code-quality)
    - [:toolbox: CMR Pipeline](./#toolbox-cmr-pipeline)
    - [:toolbox: Pre-commit Hooks](./#toolbox-pre-commit-hooks)
  - [:wrench: Configuration](./#wrench-configuration)
  - [:control_knobs: Customization](./#control_knobs-customization)
  - [:hammer_and_wrench: Common Problems](./#hammer_and_wrench-common-problems)

## :clipboard: Requirements

<!-- <llm prompt="Development.Requirements" applied> -->

- Node.js 20 or later
- `pnpm` with Corepack enabled for workspace installs and scripts
- Git for repository operations and submodule-aware workflows
- GitHub CLI (`gh`) if you plan to use issue, label, milestone, or other GitHub-backed commands
- `pre-commit` if you want the optional local hook workflow

<!-- </llm> -->

## :inbox_tray: Installation

### :inbox_tray: Clone the repository

<!-- <code lang="bash"> -->

<!-- <data name="REPO_REMOTE"> -->

<!-- <var key="repo.remote" applied> -->git@github.com:chimera-lab/chimera-lab-cli.app.git<!-- </var> -->

<!-- </data name="REPO_REMOTE"> -->

<!-- <data name="REPO_NAME"> -->

<!-- <var key="repo.name" applied> -->chimera-lab-cli.app<!-- </var> -->

<!-- </data name="REPO_NAME"> -->

```bash
REPO_REMOTE=git@github.com:chimera-lab/chimera-lab-cli.app.git # cmr
REPO_NAME=chimera-lab-cli.app # cmr

git clone $REPO_REMOTE
cd $REPO_NAME
```

<!-- </code> -->

### :inbox_tray: Create development environment

<!-- <llm prompt="Development.Installation" applied> -->

Use the Node version declared by the repository before running any workspace commands. If you use `nvm`, run `nvm use`; otherwise install Node 20+ manually.

It is also recommended to enable Corepack so the expected `pnpm` version is available:

```bash
corepack enable
```

<!-- </llm> -->

### :inbox_tray: Install dependencies

<!-- <llm prompt="Development.InstallDependencies" applied> -->

Install dependencies from the repository root so all workspace packages are linked correctly:

```bash
pnpm install
```

Then build the packages once to generate `dist/` output for the CLI and shared libraries:

```bash
pnpm build
```

<!-- </llm> -->

### :inbox_tray: Install pre-commit hooks (optional but recommended)

<!-- <llm prompt="Development.PreCommitHooks" applied> -->

If you use pre-commit locally, install the tool in your environment and register the hooks for this repository:

```bash
pre-commit install
```

The configured hooks cover common file hygiene checks plus markdown and YAML formatting, so they are useful for catching documentation and metadata issues before you commit.

<!-- </llm> -->

## :keyboard: Usage

<!-- <llm prompt="Development.Usage" applied> -->

During development, run the CLI from source with `pnpm cli:dev -- <command>`. This is the fastest way to exercise command behavior without reinstalling the package after every change.

```bash
pnpm cli:dev -- --help
pnpm cli:dev -- repo info
pnpm cli:dev -- docs list
pnpm cli:dev -- config check
```

After a build, the compiled `cmr` entrypoint is available from `packages/cli/dist/` for workflows that need the built output.

<!-- </llm> -->

## :toolbox: Tools

### :toolbox: Running Tests

<!-- <llm prompt="Development.Tests" applied> -->

Run the full automated test suite from the repository root:

```bash
pnpm test
```

The project uses Vitest in a Node environment and discovers test files across workspace packages, so running tests at the root is the normal workflow.

<!-- </llm> -->

### :toolbox: Code Quality

<!-- <llm prompt="Development.CodeQuality" applied> -->

Use the standard repository scripts for static checks and formatting:

```bash
pnpm lint
pnpm typecheck
pnpm format:check
```

To rewrite formatting issues instead of only reporting them, run `pnpm format` or `pnpm lint:fix` where appropriate.

<!-- </llm> -->

### :toolbox: CMR Pipeline

<!-- <llm prompt="Development.CmrPipeline" applied> -->

The CLI includes its own documentation and repository validation workflow. Common commands are:

```bash
pnpm cli:dev -- docs fix --tags
pnpm cli:dev -- docs render --apply
pnpm cli:dev -- config check
pnpm cli:dev -- meta validate
pnpm cli:dev -- docs check
```

These commands mirror the repository's CMR pipeline flow: normalize directives, render generated content, then validate configuration, metadata, and documentation.

<!-- </llm> -->

### :toolbox: Pre-commit Hooks

<!-- <llm prompt="Development.PreCommitTools" applied> -->

The local hook set runs lightweight quality gates before each commit, including whitespace and file-ending fixes, YAML/TOML/JSON validation, large-file and merge-conflict checks, markdown formatting through `mdformat`, and YAML formatting through Prettier.

To run the same checks manually across all files, use:

```bash
pre-commit run --all-files
```

<!-- </llm> -->

## :wrench: Configuration

<!-- <llm prompt="Development.Configuration" applied> -->

Use `cmr config show` to inspect discovered paths and active environment settings, `cmr config show --effective` to inspect merged configuration, and `cmr config check` to catch missing or invalid setup.

In practice, the most important local settings are the organization root discovery path and the selected GitHub backend. If automatic discovery does not work in your shell, set `CHIMERA_LAB_CLI_ORG_PATH`; if GitHub-backed commands are unavailable, authenticate with `gh auth login` and confirm status with `cmr config github`.

<!-- </llm> -->

## :control_knobs: Customization

<!-- <llm prompt="Development.Customization" applied> -->

Most customization happens through repository or organization configuration under `.chimera-lab/`, where defaults, validation behavior, metadata, templates, and rendering inputs can be defined and inherited.

For code style and editor behavior, this repository already ships shared defaults through `tsconfig.json`, ESLint, Prettier, and EditorConfig. Prefer adjusting those existing files rather than introducing one-off local conventions.

<!-- </llm> -->

## :hammer_and_wrench: Common Problems

<!-- <llm prompt="Development.CommonProblems" applied> -->

- If commands fail unexpectedly, verify the Node version first; the workspace expects Node 20+.
- If `pnpm` is missing, run `corepack enable` or install `pnpm` explicitly.
- If repo or org paths are not detected, run `cmr config check` and set `CHIMERA_LAB_CLI_ORG_PATH` when needed.
- If GitHub operations are unavailable, run `gh auth login` and confirm backend selection with `cmr config github`.
- If the built CLI is missing, run `pnpm build`; for day-to-day development, prefer `pnpm cli:dev -- <command>`.
- If documentation checks fail after template work, rerun the render and validation flow before debugging individual files.

<!-- </llm> -->
