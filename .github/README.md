# Chimera-lab - Template Repository

<!--(version=1.0.0)-->

![Chimera-lab :lion: :goat: :snake:](https://github.com/chimera-lab/art/blob/main/logo/novem/chimera-lab-banner.png "Chimera-lab")

## Table of Content

- [Chimera-lab - Template Repository](#chimera-lab---template-repository)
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

### :clipboard: Requirements

- Python 3.x (or relevant runtime)
- Git for version control
- Access to GitHub repositories (for templates and submodules)
- IDE with plugin support (optional, for assisted documentation)

### :triangular_ruler: Technologies

- GitHub repositories and template mechanism
- GraphML generation for project visualization
- YAML/JSON for structured project configuration

### :toolbox: Tools

- GitHub CLI
- GitHub API

### :inbox_tray: Installation

## :telescope: Overview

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

The goal is to simplify technical knowledge management, keeping projects structured, adaptable, and under control.

## :wrench: Configuration

Configuration allows centralization and standardization of project paths, templates, and rules to ensure consistency across repositories.

### :wrench: Environment

#### :wrench: CHIMERA_LAB_CLI_ORG_PATH

Sets the default path for the chimera-lab super-repository root directory, enabling centralized management of templates, projects, and submodules.

### :wrench: Files

#### :wrench: ${ORGANIZATION_PATH}/.chimera-lab/milestones.json

Used to manage default milestones.

#### :wrench: ${ORGANIZATION_PATH}/chimera-lab/labels.json

Used to manage default labels.

#### :wrench: ~./.chimera-lab/issues.json

Used to create issues for the current repository.

#### :wrench: ~./.chimera-lab/milestones.json

Used to create milestones for the current repository.

#### :wrench: ~./.chimera-lab/labels.json

Used to create labels for the current repository.

## :keyboard: Usage

### :keyboard: Commands

#### :keyboard: org

##### :keyboard: org list

#### :keyboard: repo

##### :keyboard: repo issues

##### :keyboard: repo milestones

##### :keyboard: repo labels

#### :keyboard: submodules

##### :keyboard: submodules update

#### :keyboard: cd

##### :keyboard: cd repo

##### :keyboard: cd org

#### :keyboard: docs

##### :keyboard: docs check

##### :keyboard: docs fix

#### :keyboard: templates

##### :keyboard: templates check

##### :keyboard: templates fix

#### :keyboard: rules

##### :keyboard: rules check

##### :keyboard: rules fix

#### :keyboard: graph

##### :keyboard: level

##### :keyboard: graph all

##### :keyboard: graph network

##### :keyboard: graph templates

##### :keyboard: graph commits

##### :keyboard: graph tree

##### :keyboard: graph terms

#### :keyboard: tree

#### :keyboard: terms

##### :keyboard: terms search

##### :keyboard: terms list

##### :keyboard: terms link

#### :keyboard: workspace

##### :keyboard: workspace create

##### :keyboard: workspace delete

##### :keyboard: workspace checkout

#### :keyboard: project

##### :keyboard: project issues

##### :keyboard: project docs

##### :keyboard: project plan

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

- GitHub Documentation on Templates
- GraphML specification
- CLI and automation best practices

### :busts_in_silhouette: Contributing

- Follow the contribution guidelines in the repository.
- Ensure template rules and README generation are maintained.
- Add new modular templates or improve existing ones.

### :medal_military: Credits
