# Chimera-lab - Chimera-LAB CLI

## :book: Table of Contents

- [Chimera-lab - Chimera-LAB CLI](#chimera-lab---chimera-lab-cli)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:books: :book: Table of content](#books-book-table-of-content)
  - [:books: :book: Table of content](#books-book-table-of-content-1)
  - [:loudspeaker: Introduction](#loudspeaker-introduction)
    - [:clipboard: Requirements](#clipboard-requirements)
    - [:triangular\_ruler: Technologies](#triangular_ruler-technologies)
    - [:toolbox: Tools](#toolbox-tools)
    - [📥 :inbox\_tray: Installation](#-inbox_tray-installation)
  - [:clipboard: :telescope: Overview](#clipboard-telescope-overview)
  - [:wrench: :wrench: Configuration](#wrench-wrench-configuration)
    - [:wrench: Environment](#wrench-environment)
      - [:wrench: CHIMERA\_LAB\_CLI\_ORG\_PATH](#wrench-chimera_lab_cli_org_path)
      - [:wrench: GitHub Authentication (v0.3.0+)](#wrench-github-authentication-v030)
    - [:wrench: Files](#wrench-files)
      - [:wrench: ${ORGANIZATION\_PATH}/.chimera-lab/settings.json](#wrench-organization_pathchimera-labsettingsjson)
      - [:wrench: ${ORGANIZATION\_PATH}/.chimera-lab/meta.json](#wrench-organization_pathchimera-labmetajson)
      - [:wrench: ${REPOSITORY\_PATH}/.chimera-lab/meta.json](#wrench-repository_pathchimera-labmetajson)
  - [:robot: AI Agents](#robot-ai-agents)
    - [:robot: Available Agents](#robot-available-agents)
    - [:robot: Knowledge Base](#robot-knowledge-base)
  - [🚀 :keyboard: Usage](#-keyboard-usage)
    - [:keyboard: Commands](#keyboard-commands)
      - [:keyboard: org](#keyboard-org)
        - [:keyboard: org list](#keyboard-org-list)
        - [:keyboard: org topic](#keyboard-org-topic)
        - [:keyboard: org terms](#keyboard-org-terms)
        - [:keyboard: org guides](#keyboard-org-guides)
        - [:keyboard: org projects](#keyboard-org-projects)
      - [:keyboard: repo](#keyboard-repo)
        - [:keyboard: repo issues](#keyboard-repo-issues)
        - [:keyboard: repo milestones](#keyboard-repo-milestones)
        - [:keyboard: repo labels](#keyboard-repo-labels)
      - [:keyboard: submodules](#keyboard-submodules)
        - [:keyboard: submodules update](#keyboard-submodules-update)
      - [:keyboard: wd](#keyboard-wd)
      - [:keyboard: docs](#keyboard-docs)
        - [:keyboard: docs check](#keyboard-docs-check)
        - [:keyboard: docs fix](#keyboard-docs-fix)
      - [:keyboard: templates](#keyboard-templates)
        - [:keyboard: templates update](#keyboard-templates-update)
      - [:keyboard: rules](#keyboard-rules)
        - [:keyboard: rules check](#keyboard-rules-check)
        - [:keyboard: rules fix](#keyboard-rules-fix)
      - [:keyboard: graph](#keyboard-graph)
        - [:keyboard: level](#keyboard-level)
        - [:keyboard: graph all](#keyboard-graph-all)
        - [:keyboard: graph network](#keyboard-graph-network)
        - [:keyboard: graph templates](#keyboard-graph-templates)
        - [:keyboard: graph commits](#keyboard-graph-commits)
        - [:keyboard: graph tree](#keyboard-graph-tree)
        - [:keyboard: graph terms](#keyboard-graph-terms)
      - [:keyboard: tree](#keyboard-tree)
      - [:keyboard: terms](#keyboard-terms)
        - [:keyboard: terms search](#keyboard-terms-search)
        - [:keyboard: terms list](#keyboard-terms-list)
        - [:keyboard: terms link](#keyboard-terms-link)
      - [:keyboard: workspace](#keyboard-workspace)
        - [:keyboard: workspace create](#keyboard-workspace-create)
        - [:keyboard: workspace delete](#keyboard-workspace-delete)
        - [:keyboard: workspace checkout](#keyboard-workspace-checkout)
      - [:keyboard: project](#keyboard-project)
        - [:keyboard: project issues](#keyboard-project-issues)
        - [:keyboard: project docs](#keyboard-project-docs)
        - [:keyboard: project plan](#keyboard-project-plan)
    - [:keyboard: Examples](#keyboard-examples)
      - [:keyboard: Navigating on an organization based on chimera-lab](#keyboard-navigating-on-an-organization-based-on-chimera-lab)
      - [:keyboard: Creating a new repository with template, default lables and default milestones](#keyboard-creating-a-new-repository-with-template-default-lables-and-default-milestones)
      - [:keyboard: Creating a new project with dedicated project repository](#keyboard-creating-a-new-project-with-dedicated-project-repository)
  - [:paperclip: Appendix](#paperclip-appendix)
    - [:notebook: Notes](#notebook-notes)
    - [:books: References](#books-references)
    - [👥 :busts\_in\_silhouette: Contributing](#-busts_in_silhouette-contributing)
    - [👏 :medal\_military: Credits](#-medal_military-credits)

## :books: :book: Table of content

- [Chimera-lab - Chimera-LAB CLI](#chimera-lab---chimera-lab-cli)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:books: :book: Table of content](#books-book-table-of-content)
  - [:books: :book: Table of content](#books-book-table-of-content-1)
  - [:loudspeaker: Introduction](#loudspeaker-introduction)
    - [:clipboard: Requirements](#clipboard-requirements)
    - [:triangular\_ruler: Technologies](#triangular_ruler-technologies)
    - [:toolbox: Tools](#toolbox-tools)
    - [📥 :inbox\_tray: Installation](#-inbox_tray-installation)
  - [:clipboard: :telescope: Overview](#clipboard-telescope-overview)
  - [:wrench: :wrench: Configuration](#wrench-wrench-configuration)
    - [:wrench: Environment](#wrench-environment)
      - [:wrench: CHIMERA\_LAB\_CLI\_ORG\_PATH](#wrench-chimera_lab_cli_org_path)
      - [:wrench: GitHub Authentication (v0.3.0+)](#wrench-github-authentication-v030)
    - [:wrench: Files](#wrench-files)
      - [:wrench: ${ORGANIZATION\_PATH}/.chimera-lab/settings.json](#wrench-organization_pathchimera-labsettingsjson)
      - [:wrench: ${ORGANIZATION\_PATH}/.chimera-lab/meta.json](#wrench-organization_pathchimera-labmetajson)
      - [:wrench: ${REPOSITORY\_PATH}/.chimera-lab/meta.json](#wrench-repository_pathchimera-labmetajson)
  - [:robot: AI Agents](#robot-ai-agents)
    - [:robot: Available Agents](#robot-available-agents)
    - [:robot: Knowledge Base](#robot-knowledge-base)
  - [🚀 :keyboard: Usage](#-keyboard-usage)
    - [:keyboard: Commands](#keyboard-commands)
      - [:keyboard: org](#keyboard-org)
        - [:keyboard: org list](#keyboard-org-list)
        - [:keyboard: org topic](#keyboard-org-topic)
        - [:keyboard: org terms](#keyboard-org-terms)
        - [:keyboard: org guides](#keyboard-org-guides)
        - [:keyboard: org projects](#keyboard-org-projects)
      - [:keyboard: repo](#keyboard-repo)
        - [:keyboard: repo issues](#keyboard-repo-issues)
        - [:keyboard: repo milestones](#keyboard-repo-milestones)
        - [:keyboard: repo labels](#keyboard-repo-labels)
      - [:keyboard: submodules](#keyboard-submodules)
        - [:keyboard: submodules update](#keyboard-submodules-update)
      - [:keyboard: wd](#keyboard-wd)
      - [:keyboard: docs](#keyboard-docs)
        - [:keyboard: docs check](#keyboard-docs-check)
        - [:keyboard: docs fix](#keyboard-docs-fix)
      - [:keyboard: templates](#keyboard-templates)
        - [:keyboard: templates update](#keyboard-templates-update)
      - [:keyboard: rules](#keyboard-rules)
        - [:keyboard: rules check](#keyboard-rules-check)
        - [:keyboard: rules fix](#keyboard-rules-fix)
      - [:keyboard: graph](#keyboard-graph)
        - [:keyboard: level](#keyboard-level)
        - [:keyboard: graph all](#keyboard-graph-all)
        - [:keyboard: graph network](#keyboard-graph-network)
        - [:keyboard: graph templates](#keyboard-graph-templates)
        - [:keyboard: graph commits](#keyboard-graph-commits)
        - [:keyboard: graph tree](#keyboard-graph-tree)
        - [:keyboard: graph terms](#keyboard-graph-terms)
      - [:keyboard: tree](#keyboard-tree)
      - [:keyboard: terms](#keyboard-terms)
        - [:keyboard: terms search](#keyboard-terms-search)
        - [:keyboard: terms list](#keyboard-terms-list)
        - [:keyboard: terms link](#keyboard-terms-link)
      - [:keyboard: workspace](#keyboard-workspace)
        - [:keyboard: workspace create](#keyboard-workspace-create)
        - [:keyboard: workspace delete](#keyboard-workspace-delete)
        - [:keyboard: workspace checkout](#keyboard-workspace-checkout)
      - [:keyboard: project](#keyboard-project)
        - [:keyboard: project issues](#keyboard-project-issues)
        - [:keyboard: project docs](#keyboard-project-docs)
        - [:keyboard: project plan](#keyboard-project-plan)
    - [:keyboard: Examples](#keyboard-examples)
      - [:keyboard: Navigating on an organization based on chimera-lab](#keyboard-navigating-on-an-organization-based-on-chimera-lab)
      - [:keyboard: Creating a new repository with template, default lables and default milestones](#keyboard-creating-a-new-repository-with-template-default-lables-and-default-milestones)
      - [:keyboard: Creating a new project with dedicated project repository](#keyboard-creating-a-new-project-with-dedicated-project-repository)
  - [:paperclip: Appendix](#paperclip-appendix)
    - [:notebook: Notes](#notebook-notes)
    - [:books: References](#books-references)
    - [👥 :busts\_in\_silhouette: Contributing](#-busts_in_silhouette-contributing)
    - [👏 :medal\_military: Credits](#-medal_military-credits)

## :books: :book: Table of content

- [Chimera-lab - Chimera-LAB CLI](#chimera-lab---chimera-lab-cli)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:books: :book: Table of content](#books-book-table-of-content)
  - [:books: :book: Table of content](#books-book-table-of-content-1)
  - [:loudspeaker: Introduction](#loudspeaker-introduction)
    - [:clipboard: Requirements](#clipboard-requirements)
    - [:triangular\_ruler: Technologies](#triangular_ruler-technologies)
    - [:toolbox: Tools](#toolbox-tools)
    - [📥 :inbox\_tray: Installation](#-inbox_tray-installation)
  - [:clipboard: :telescope: Overview](#clipboard-telescope-overview)
  - [:wrench: :wrench: Configuration](#wrench-wrench-configuration)
    - [:wrench: Environment](#wrench-environment)
      - [:wrench: CHIMERA\_LAB\_CLI\_ORG\_PATH](#wrench-chimera_lab_cli_org_path)
      - [:wrench: GitHub Authentication (v0.3.0+)](#wrench-github-authentication-v030)
    - [:wrench: Files](#wrench-files)
      - [:wrench: ${ORGANIZATION\_PATH}/.chimera-lab/settings.json](#wrench-organization_pathchimera-labsettingsjson)
      - [:wrench: ${ORGANIZATION\_PATH}/.chimera-lab/meta.json](#wrench-organization_pathchimera-labmetajson)
      - [:wrench: ${REPOSITORY\_PATH}/.chimera-lab/meta.json](#wrench-repository_pathchimera-labmetajson)
  - [:robot: AI Agents](#robot-ai-agents)
    - [:robot: Available Agents](#robot-available-agents)
    - [:robot: Knowledge Base](#robot-knowledge-base)
  - [🚀 :keyboard: Usage](#-keyboard-usage)
    - [:keyboard: Commands](#keyboard-commands)
      - [:keyboard: org](#keyboard-org)
        - [:keyboard: org list](#keyboard-org-list)
        - [:keyboard: org topic](#keyboard-org-topic)
        - [:keyboard: org terms](#keyboard-org-terms)
        - [:keyboard: org guides](#keyboard-org-guides)
        - [:keyboard: org projects](#keyboard-org-projects)
      - [:keyboard: repo](#keyboard-repo)
        - [:keyboard: repo issues](#keyboard-repo-issues)
        - [:keyboard: repo milestones](#keyboard-repo-milestones)
        - [:keyboard: repo labels](#keyboard-repo-labels)
      - [:keyboard: submodules](#keyboard-submodules)
        - [:keyboard: submodules update](#keyboard-submodules-update)
      - [:keyboard: wd](#keyboard-wd)
      - [:keyboard: docs](#keyboard-docs)
        - [:keyboard: docs check](#keyboard-docs-check)
        - [:keyboard: docs fix](#keyboard-docs-fix)
      - [:keyboard: templates](#keyboard-templates)
        - [:keyboard: templates update](#keyboard-templates-update)
      - [:keyboard: rules](#keyboard-rules)
        - [:keyboard: rules check](#keyboard-rules-check)
        - [:keyboard: rules fix](#keyboard-rules-fix)
      - [:keyboard: graph](#keyboard-graph)
        - [:keyboard: level](#keyboard-level)
        - [:keyboard: graph all](#keyboard-graph-all)
        - [:keyboard: graph network](#keyboard-graph-network)
        - [:keyboard: graph templates](#keyboard-graph-templates)
        - [:keyboard: graph commits](#keyboard-graph-commits)
        - [:keyboard: graph tree](#keyboard-graph-tree)
        - [:keyboard: graph terms](#keyboard-graph-terms)
      - [:keyboard: tree](#keyboard-tree)
      - [:keyboard: terms](#keyboard-terms)
        - [:keyboard: terms search](#keyboard-terms-search)
        - [:keyboard: terms list](#keyboard-terms-list)
        - [:keyboard: terms link](#keyboard-terms-link)
      - [:keyboard: workspace](#keyboard-workspace)
        - [:keyboard: workspace create](#keyboard-workspace-create)
        - [:keyboard: workspace delete](#keyboard-workspace-delete)
        - [:keyboard: workspace checkout](#keyboard-workspace-checkout)
      - [:keyboard: project](#keyboard-project)
        - [:keyboard: project issues](#keyboard-project-issues)
        - [:keyboard: project docs](#keyboard-project-docs)
        - [:keyboard: project plan](#keyboard-project-plan)
    - [:keyboard: Examples](#keyboard-examples)
      - [:keyboard: Navigating on an organization based on chimera-lab](#keyboard-navigating-on-an-organization-based-on-chimera-lab)
      - [:keyboard: Creating a new repository with template, default lables and default milestones](#keyboard-creating-a-new-repository-with-template-default-lables-and-default-milestones)
      - [:keyboard: Creating a new project with dedicated project repository](#keyboard-creating-a-new-project-with-dedicated-project-repository)
  - [:paperclip: Appendix](#paperclip-appendix)
    - [:notebook: Notes](#notebook-notes)
    - [:books: References](#books-references)
    - [👥 :busts\_in\_silhouette: Contributing](#-busts_in_silhouette-contributing)
    - [👏 :medal\_military: Credits](#-medal_military-credits)

## :loudspeaker: Introduction

Chimera-LAB CLI is a Python-powered command-line tool that provides a structured and modular way to maintain and share projects, ideas, and study materials across chimera-lab organizations. It enables template reuse, automated documentation, project visualization, and intelligent automation with AI agent coordination to simplify knowledge and planning management.

Designed to help organizations and individuals managing multiple repositories maintain consistency across documentation, issues, milestones, and workflows with built-in support for repository discovery, GitHub integration, and GraphML visualization.

### :clipboard: Requirements

- **Python 3.8+** with pip
- **Git** for version control
- Access to GitHub repositories (for templates and submodules)
- [GitHub CLI (`gh`)](https://cli.github.com/) configured with authentication
- Virtual environment (recommended): `python -m venv .venv`

### :triangular_ruler: Technologies

- **Python 3.8+** - Core programming language
- **Typer** - CLI framework for command implementation
- **Rich** - Terminal formatting and output styling
- **Pydantic** - Data validation with type hints
- **GitPython** - Git operations and repository traversal
- **requests** - GitHub API integration
- GitHub repositories and template mechanism
- GraphML generation for project visualization
- YAML/JSON for structured project configuration

### :toolbox: Tools

- GitHub CLI
- GitHub API
- Graphviz (optional, for graph rendering)
- jq (optional, for JSON handling)

### 📥 :inbox_tray: Installation

```sh

## Clone the repository

git clone https://github.com/chimera-lab/chimera-lab-cli.app.git

## :file_folder: Enter the directory

cd chimera-lab-cli.app

## Create virtual environment (recommended)

python -m venv .venv

## Activate virtual environment

source .venv/bin/activate  # Linux/Mac

## or

.venv\Scripts\activate     # Windows

## :inbox_tray: Install the CLI in editable mode

pip install -e .

## 📥 Verify installation

cmr --help
```

## :clipboard: :telescope: Overview

The goal is to simplify technical knowledge management, keeping projects structured, adaptable, and under control.\
This is particularly useful in large organizations with multiple teams, but also scales well for personal learning projects.

- **Template versioning**
  - Automated update
  - Automated template change
  - Modular templates with inheritance for reusable structures
- **Organization rules**
  - Validation and enforcement of project and repository rules
- **Automated README**
  - Generates README.md based on project type
  - Supports reusable headers and content fragments
- **Automated GraphML generation**
  - Analysis of relations, types, and templates
  - Visualizations of networks, trees, and commit history
- **Watchers**
  - Monitors documentation updates
  - Monitors submodules

## :wrench: :wrench: Configuration

Configuration centralizes and standardizes project paths, templates, and rules to ensure consistency across repositories.

### :wrench: Environment

#### :wrench: CHIMERA_LAB_CLI_ORG_PATH

Defines the default path for the Chimera-LAB super-repository root directory, enabling centralized management of templates, projects, and submodules.

#### :wrench: GitHub Authentication (v0.3.0+)

**Preferred Method: gh CLI** (Recommended)

The CLI now uses GitHub CLI (`gh`) for better user experience:

```bash
# Install gh CLI (if not already installed)
# See: https://cli.github.com/

# Authenticate (once)
gh auth login

# Verify authentication
cmr config github status

# All GitHub operations now work automatically!
cmr repo issues push
cmr repo labels pull
cmr repo milestones sync
```

**Why gh CLI?**

- No token management needed (gh handles authentication)
- Better security (credentials managed by gh)
- Automatic token refresh
- Works with 2FA and SSO
- User-friendly authentication flow

**Legacy Method: API Token** (Backward Compatible)

For environments where gh CLI is not available:

```bash
# Generate token at: https://github.com/settings/tokens
# Required scopes: repo, read:org, admin:public_key

export CHIMERA_LAB_CLI_GITHUB_API=ghp_your_token_here
```

**Backend Selection:**

The CLI automatically selects the best backend:

1. Check `CHIMERA_LAB_GITHUB_BACKEND` env var (force specific backend)
1. Use `gh` CLI if installed and authenticated
1. Fall back to `CHIMERA_LAB_CLI_GITHUB_API` token
1. Error if neither configured

```bash
# Force specific backend (optional)
export CHIMERA_LAB_GITHUB_BACKEND=cli  # Force gh CLI
export CHIMERA_LAB_GITHUB_BACKEND=api  # Force REST API

# Check backend status
cmr config github status         # Quick status
cmr config github status -v      # Detailed (with rate limits)
```

**Migration Note:**

- Existing setups with `CHIMERA_LAB_CLI_GITHUB_API` continue to work
- No immediate action required
- We recommend migrating to `gh auth login` for better UX

### :wrench: Files

#### :wrench: ${ORGANIZATION_PATH}/.chimera-lab/settings.json

Stores default milestones, labels, status for repositories within the organization.

#### :wrench: ${ORGANIZATION_PATH}/.chimera-lab/meta.json

Metadata about organization, projects, template, org, repository, docs.

#### :wrench: ${REPOSITORY_PATH}/.chimera-lab/meta.json

Metadata about repository, projects, template, org, repository, docs.

## :robot: AI Agents

Chimera-LAB CLI uses AI agents for coordinated development, documentation, and repository management. Each agent has specific responsibilities and works with the knowledge base.

### :robot: Available Agents

- **prompt-engineer** (`.github/agents/prompt-engineer.agent.md`)

  - Creates and maintains agents and prompts
  - Ensures consistency across agent definitions
  - Updates knowledge base references

- **project-manager** (`.github/agents/project-manager.agent.md`)

  - Coordinates CLI feature development and releases
  - Manages milestones and versioning (semantic versioning)
  - Plans feature implementation with other agents
  - Tracks documentation coverage

- **cli-developer** (`.github/agents/cli-developer.agent.md`)

  - Implements CLI commands using Typer framework
  - Works with Rich for formatted output
  - Integrates Pydantic models for data validation
  - Uses Walker pattern for repository discovery

- **python-architect** (`.github/agents/python-architect.agent.md`)

  - Designs module architecture and type systems
  - Defines Pydantic models and interfaces
  - Ensures code quality and maintainability
  - Reviews architectural decisions

- **technical-writer** (`.github/agents/technical-writer.agent.md`)

  - Maintains CLI documentation and knowledge base
  - Documents commands with usage examples
  - Updates README, ARCHITECTURE, and guidelines
  - Ensures documentation stays synchronized with code

- **repository-manager** (`.github/agents/repository-manager.agent.md`)

  - Manages Git operations and GitHub workflows
  - Handles issue/PR lifecycle and labeling
  - Creates releases and tags
  - Enforces commit conventions

### :robot: Knowledge Base

AI-optimized reference files in `.github/knowledge/`:

- **system.knowledge.md** - CLI architecture, module structure, configuration patterns
- **commands.knowledge.md** - Complete command reference with syntax and examples
- **organization.knowledge.md** - Repository naming conventions (.topic, .project, .app, etc.)
- **repository.knowledge.md** - Repository management patterns (issues, milestones, labels)
- **automation.knowledge.md** - Rules, templates, and automation features

Detailed documentation in `.github/docs/`:

- **ARCHITECTURE.md** - Technical architecture and data flow
- **DEVELOPMENT.md** - Development workflow and setup guide
- **CLI_GUIDELINES.md** - Command implementation standards
- **ORGANIZATION_STRUCTURE.md** - Repository structure conventions

## 🚀 :keyboard: Usage

Chimera-LAB CLI provides a set of commands to manage organizations, repositories, projects, templates, documentation, graphs, workspaces, and terms efficiently.

### :keyboard: Commands

#### :keyboard: org

Manage organizations within Chimera-LAB.

##### :keyboard: org list

Lists all available organizations under the path defined by `CHIMERA_LAB_CLI_ORG_PATH`.

##### :keyboard: org topic

Org Topics

##### :keyboard: org terms

Org Terms

##### :keyboard: org guides

Org Guides

##### :keyboard: org projects

Org Projects

#### :keyboard: repo

Manage repositories within an organization, including issues, milestones, and labels.

##### :keyboard: repo issues

Create or synchronize issues from a JSON template.

##### :keyboard: repo milestones

Create or synchronize milestones from a JSON template.

##### :keyboard: repo labels

Create or synchronize labels from a JSON template.

#### :keyboard: submodules

Manage Git submodules within super-repositories.

##### :keyboard: submodules update

Updates all submodules recursively, including reverse updates for nested super-repositories.

#### :keyboard: wd

Display or navigate working directory paths. Prints paths for org or repo, and resolves repository locations with fuzzy search.

#### :keyboard: docs

Validate and fix local documentation.

##### :keyboard: docs check

Checks for inconsistencies in the documentation of the current repository.

##### :keyboard: docs fix

Automatically fixes detected documentation issues.

#### :keyboard: templates

Validate and fix repository templates.

##### :keyboard: templates update

Updates repository to the latest template version

#### :keyboard: rules

Validate and fix project rules.

##### :keyboard: rules check

Checks if the repository follows the organization’s defined rules.

##### :keyboard: rules fix

Applies automatic fixes to ensure compliance with project rules.

#### :keyboard: graph

Generate project visualizations and reports.

##### :keyboard: level

Displays the hierarchical level of a repository or project.

##### :keyboard: graph all

Generates a complete graph of all projects, repositories, and templates.

##### :keyboard: graph network

Generates a network graph showing connections between projects and templates.

##### :keyboard: graph templates

Generates a graph showing relationships between templates and repositories.

##### :keyboard: graph commits

Generates a commit history graph.

##### :keyboard: graph tree

Generates a hierarchical tree of projects.

##### :keyboard: graph terms

Generates a graph showing term relationships between projects.

#### :keyboard: tree

Displays a tree view of the current repository or organization.

#### :keyboard: terms

Manage project terms and concepts.

##### :keyboard: terms search

Searches for a specific term within the organization or project.

##### :keyboard: terms list

Lists all defined terms.

##### :keyboard: terms link

Return the term link.

#### :keyboard: workspace

Manage workspaces including paths, environment variables, and VSCode setups.

##### :keyboard: workspace create

Creates a new workspace with paths, tabs, and environment configurations.

##### :keyboard: workspace delete

Deletes an existing workspace.

##### :keyboard: workspace checkout

Activates an existing workspace, adjusting paths, environment variables, application and browser tabs for the current session.

#### :keyboard: project

Manage projects and dedicated project repositories.

##### :keyboard: project issues

Creates or synchronizes project-specific issues.

##### :keyboard: project docs

Validates or fixes project documentation.

##### :keyboard: project plan

Generates project planning based on milestones, templates, and rules.

### :keyboard: Examples

#### :keyboard: Navigating on an organization based on chimera-lab

```sh

## :file_folder: Changes directory to the main organization.

cmr cd

## :file_folder: Changes directory repository website.laravel_app

## Searches the project recursively

cmr cd website.laravel_app
```

#### :keyboard: Creating a new repository with template, default lables and default milestones

```sh

## Creates a new repository with the laravel_app.template as template.

## Default lables and milestones will be added to the repository

cmr repo create website.laravel_app
```

#### :keyboard: Creating a new project with dedicated project repository

```sh

## Creates a new project for the organization named website@${ORGANIZATION}.

## Also create a dedicated repository, website.project and adds it to projects.topic.

cmr project create website
```

## :paperclip: Appendix

### :notebook: Notes

> To use a [repository :mag:](https://github.com/chimera-lab/template-topic/tree/main/.github#glossary-mag) as a template, create it and set it as a template in `Settings -> General -> Template repository`. \
> README.md files can be placed outside the project's root if needed (see [GitHub - About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes#about-readmes)).

### :books: References

### 👥 :busts_in_silhouette: Contributing

### 👏 :medal_military: Credits
