# Chimera-lab - Chimera-LAB CLI

<!--(version=1.0.0)-->

![Chimera-lab :lion: :goat: :snake:](https://github.com/chimera-lab/art/blob/main/logo/novem/chimera-lab-banner.png "Chimera-lab")

## Table of Content

- [Chimera-lab - Chimera-LAB CLI](#chimera-lab---chimera-lab-cli)
  - [Table of Content](#table-of-content)
  - [:loudspeaker: Introduction](#loudspeaker-introduction)
    - [:clipboard: Requirements](#clipboard-requirements)
    - [:triangular\_ruler: Technologies](#triangular_ruler-technologies)
    - [:toolbox: Tools](#toolbox-tools)
    - [:inbox\_tray: Installation](#inbox_tray-installation)
  - [:telescope: Overview](#telescope-overview)
  - [:wrench: Configuration](#wrench-configuration)
    - [:wrench: Environment](#wrench-environment)
      - [:wrench: CHIMERA\_LAB\_CLI\_ORG\_PATH](#wrench-chimera_lab_cli_org_path)
      - [:wrench: CHIMERA\_LAB\_CLI\_GITHUB\_API](#wrench-chimera_lab_cli_github_api)
    - [:wrench: Files](#wrench-files)
      - [:wrench: ${ORGANIZATION\_PATH}/.chimera-lab/milestones.json](#wrench-organization_pathchimera-labmilestonesjson)
      - [:wrench: ${ORGANIZATION\_PATH}/chimera-lab/labels.json](#wrench-organization_pathchimera-lablabelsjson)
      - [:wrench: ~./.chimera-lab/issues.json](#wrench-chimera-labissuesjson)
      - [:wrench: ~./.chimera-lab/milestones.json](#wrench-chimera-labmilestonesjson)
      - [:wrench: ~./.chimera-lab/labels.json](#wrench-chimera-lablabelsjson)
  - [:keyboard: Usage](#keyboard-usage)
    - [:keyboard: Commands](#keyboard-commands)
      - [:keyboard: org](#keyboard-org)
        - [:keyboard: org list](#keyboard-org-list)
      - [:keyboard: repo](#keyboard-repo)
        - [:keyboard: repo issues](#keyboard-repo-issues)
        - [:keyboard: repo milestones](#keyboard-repo-milestones)
        - [:keyboard: repo labels](#keyboard-repo-labels)
      - [:keyboard: submodules](#keyboard-submodules)
        - [:keyboard: submodules update](#keyboard-submodules-update)
      - [:keyboard: cd](#keyboard-cd)
        - [:keyboard: cd repo](#keyboard-cd-repo)
        - [:keyboard: cd org](#keyboard-cd-org)
      - [:keyboard: docs](#keyboard-docs)
        - [:keyboard: docs check](#keyboard-docs-check)
        - [:keyboard: docs fix](#keyboard-docs-fix)
      - [:keyboard: templates](#keyboard-templates)
        - [:keyboard: templates check](#keyboard-templates-check)
        - [:keyboard: templates fix](#keyboard-templates-fix)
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
      - [:keyboard: Creating a new repository with template, default issues and default milestones](#keyboard-creating-a-new-repository-with-template-default-issues-and-default-milestones)
      - [:keyboard: Creating a new project with dedicated project repository](#keyboard-creating-a-new-project-with-dedicated-project-repository)
  - [:paperclip: Appendix](#paperclip-appendix)
    - [:notebook: Notes](#notebook-notes)
    - [:books: References](#books-references)
    - [:busts\_in\_silhouette: Contributing](#busts_in_silhouette-contributing)
    - [:medal\_military: Credits](#medal_military-credits)

## :loudspeaker: Introduction

Chimera-LAB provides a structured and modular way to maintain and share projects, ideas, and study materials. It allows reuse of templates, automated documentation, and project visualization and automations to simplify knowledge and planning management.

It was designed to help organizations and individuals who deal with multiple repositories maintain consistency across documentation, issues, milestones, and workflows.

### :clipboard: Requirements

- Python 3.x (or relevant runtime)
- Git for version control
- Access to GitHub repositories (for templates and submodules)
- IDE with plugin support (optional, for assisted documentation)
- [GitHub CLI (`gh`)](https://cli.github.com/) configured with authentication

### :triangular_ruler: Technologies

- GitHub repositories and template mechanism
- GraphML generation for project visualization
- YAML/JSON for structured project configuration
- Python and Bash scripting for CLI commands

### :toolbox: Tools

- GitHub CLI
- GitHub API
- Graphviz (optional, for graph rendering)
- jq (optional, for JSON handling)

### :inbox_tray: Installation

```sh
# Clone the repository
git clone https://github.com/chimera-lab/chimera-lab-cli.app.git

# Enter the directory
cd chimera-lab-cli.app

# Install the CLI globally
pip install -e .
```

## :telescope: Overview

The goal is to simplify technical knowledge management, keeping projects structured, adaptable, and under control.  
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

## :wrench: Configuration

Configuration centralizes and standardizes project paths, templates, and rules to ensure consistency across repositories.

### :wrench: Environment

#### :wrench: CHIMERA_LAB_CLI_ORG_PATH

Defines the default path for the Chimera-LAB super-repository root directory, enabling centralized management of templates, projects, and submodules.

#### :wrench: CHIMERA_LAB_CLI_GITHUB_API

Defines the default path for the Chimera-LAB super-repository root directory, enabling centralized management of templates, projects, and submodules.

### :wrench: Files

#### :wrench: ${ORGANIZATION_PATH}/.chimera-lab/milestones.json

Stores default milestones for repositories within the organization.

#### :wrench: ${ORGANIZATION_PATH}/chimera-lab/labels.json

Stores default labels for repositories within the organization.

#### :wrench: ~./.chimera-lab/issues.json

Used to create or synchronize issues for the current repository.

#### :wrench: ~./.chimera-lab/milestones.json

Used to create or synchronize milestones for the current repository.

#### :wrench: ~./.chimera-lab/labels.json

Used to create or synchronize labels for the current repository.

## :keyboard: Usage

Chimera-LAB CLI provides a set of commands to manage organizations, repositories, projects, templates, documentation, graphs, workspaces, and terms efficiently.

### :keyboard: Commands

#### :keyboard: org

Manage organizations within Chimera-LAB.

##### :keyboard: org list

Lists all available organizations under the path defined by `CHIMERA_LAB_CLI_ORG_PATH`.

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

#### :keyboard: cd

Change directories within the organization or repository structure.

##### :keyboard: cd repo

Change to a local repository directory. The repository must exist in the organization, but not necessarily in the current working directory.

##### :keyboard: cd org

Change to the root directory of the organization.

#### :keyboard: docs

Validate and fix local documentation.

##### :keyboard: docs check

Checks for inconsistencies in the documentation of the current repository.

##### :keyboard: docs fix

Automatically fixes detected documentation issues.

#### :keyboard: templates

Validate and fix repository templates.

##### :keyboard: templates check

Checks if the repository complies with the standard templates.

##### :keyboard: templates fix

Applies automatic corrections to align the repository with the templates.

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
# Changes directory to the main organization.
cmr cd

# Changes directory repository website.laravel_app
# Searches the project recursively
cmr cd website.laravel_app
```

#### :keyboard: Creating a new repository with template, default issues and default milestones

```sh
# Creates a new repository with the laravel_app.template as template. 
# Default issues and milestones will be added to the repository
cmr repo create website.laravel_app
```

#### :keyboard: Creating a new project with dedicated project repository

```sh
# Creates a new project for the organization named website@${ORGANIZATION}.
# Also create a dedicated repository, website.project and adds it to projects.topic.
cmr project create website
```

## :paperclip: Appendix

### :notebook: Notes

> To use a [repository :mag:](https://github.com/chimera-lab/template-topic/tree/main/.github#glossary-mag) as a template, create it and set it as a template in `Settings -> General -> Template repository`. \
> README.md files can be placed outside the project's root if needed (see [GitHub - About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes#about-readmes)).

### :books: References

### :busts_in_silhouette: Contributing

### :medal_military: Credits
