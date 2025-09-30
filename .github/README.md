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
  - [:keyboard: Usage](#keyboard-usage)
    - [:keyboard: org](#keyboard-org)
    - [:keyboard: repo](#keyboard-repo)
    - [:keyboard: submodules](#keyboard-submodules)
    - [:keyboard: wd](#keyboard-wd)
    - [:keyboard: docs](#keyboard-docs)
    - [:keyboard: templates update](#keyboard-templates-update)
    - [:keyboard: rules check](#keyboard-rules-check)
    - [:keyboard: graph](#keyboard-graph)
      - [:keyboard: graph level](#keyboard-graph-level)
      - [:keyboard: graph all](#keyboard-graph-all)
      - [:keyboard: graph network](#keyboard-graph-network)
      - [:keyboard: graph templates](#keyboard-graph-templates)
      - [:keyboard: graph commits](#keyboard-graph-commits)
      - [:keyboard: graph tree](#keyboard-graph-tree)
      - [:keyboard: graph terms](#keyboard-graph-terms)
    - [:keyboard: tree](#keyboard-tree)
    - [:keyboard: workspace](#keyboard-workspace)
    - [:keyboard: project](#keyboard-project)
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

## :keyboard: Usage

### :keyboard: org

- Lists all available organizations in Chimera-LAB.
- Creates new organizations to group repositories and templates.
- Configures organizational rules and standards.

### :keyboard: repo

- Manages repos issues
- Creates new repositories within an organization.
- Applies modular and inheritable templates to repositories.
- Synchronizes repositories with updated templates.

### :keyboard: submodules

- Update automation

### :keyboard: wd

- Navigates the Chimera-LAB working directory.
- Cleans or resets the working directory when needed.
- Prepares the local environment for project operations.

### :keyboard: docs

- Automatically generates README.md based on project type.
- Inserts reusable headers and content fragments.
- Updates documentation as templates or rules change.
- Supports manual or IDE-assisted documentation.

### :keyboard: templates update

- Updates all modular templates applied to repositories.
- Propagates changes from inherited templates to dependent projects.
- Ensures structural consistency across multiple projects.

### :keyboard: rules check

- Validates organizational and project rules.
- Checks compliance with templates and README standards.
- Ensures consistency and best practices across the organization.

### :keyboard: graph

#### :keyboard: graph level

- Generates GraphML showing folder or template hierarchy.
- Analyzes dependencies between modules and templates.
- Allows detailed inspection of each repository structure.

#### :keyboard: graph all

- Generates a complete GraphML of the entire organization.
- Visualizes relationships between all repositories, templates, and submodules.
- Facilitates overall project planning and analysis.

#### :keyboard: graph network

- Generates a network graph showing connections between repositories and templates.
- Highlights dependencies and shared modules.
- Helps identify redundancies or potential bottlenecks.

#### :keyboard: graph templates

- Visualizes inheritance relationships between modular templates.
- Helps understand dependencies and structure reuse.
- Enables planning changes without breaking dependent projects.

#### :keyboard: graph commits

- Generates GraphML of repository commit history.
- Shows the evolution of templates and submodules over time.
- Assists in auditing and tracking changes.

#### :keyboard: graph tree

- Creates a tree visualization of folder and project structure.
- Facilitates hierarchical understanding of complex projects.
- Useful for navigation and quick project analysis.

#### :keyboard: graph terms

- Visualizes relationships between all term and topics.

### :keyboard: tree

- Displays the directory structure of a project in the terminal.
- Allows quick inspection of files and folders.
- Complements graphs generated by the `graph` commands.

### :keyboard: workspace

- Workspace management system, apps, envs, paths, tabs, windows

### :keyboard: project

- Project management issues, readme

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
