# :file_folder: Organization Structure

## :book: Table of Contents

- [:file\_folder: Organization Structure](#file_folder-organization-structure)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Overview](#clipboard-overview)
  - [Repository Suffixes](#repository-suffixes)
    - [`.topic` - Knowledge Topics](#topic---knowledge-topics)
    - [`.project` - Dedicated Projects](#project---dedicated-projects)
    - [`.app` - Applications](#app---applications)
    - [:package: `.package` - Packages/Libraries](#package-package---packageslibraries)
    - [`.scaffold` - Scaffolds/Boilerplates](#scaffold---scaffoldsboilerplates)
    - [`.template` - Repository Templates](#template---repository-templates)
  - [Hierarchy Levels](#hierarchy-levels)
    - [:book: Level Guidelines](#book-level-guidelines)
  - [:file\_folder: Directory Structure Example](#file_folder-directory-structure-example)
  - [Naming Conventions](#naming-conventions)
    - [Repository Names](#repository-names)
    - [Topic Names](#topic-names)
  - [:clipboard: Metadata Requirements](#clipboard-metadata-requirements)
    - [Fields](#fields)
  - [:file\_folder: Git Structure](#file_folder-git-structure)
    - [Super-Repository](#super-repository)
    - [Submodules](#submodules)
  - [Decision Tree](#decision-tree)
    - [Which Suffix to Use?](#which-suffix-to-use)
  - [Common Patterns](#common-patterns)
    - [Multi-Component Project](#multi-component-project)
    - [Package with Example](#package-with-example)
    - [Topic with Related Projects](#topic-with-related-projects)
  - [Migration from Other Systems](#migration-from-other-systems)
    - [:file\_folder: From Flat Structure](#file_folder-from-flat-structure)
    - [Adding Suffixes to Existing Repos](#adding-suffixes-to-existing-repos)
  - [Best Practices](#best-practices)
    - [Do's](#dos)
    - [Don'ts](#donts)
  - [Validation](#validation)
  - [:bulb: Examples from Real Organizations](#bulb-examples-from-real-organizations)
  - [Migrating Between Types](#migrating-between-types)
    - [Project → Package](#project-package)
    - [App → Package](#app-package)
  - [Tools and Automation](#tools-and-automation)

## :book: Table of content

- [Table of content](#table-of-content)
- [:file_folder: Organization Structure](#filefolder-organization-structure)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Overview](#clipboard-overview)
  - [Repository Suffixes](#repository-suffixes)
    - [`.topic` - Knowledge Topics](#topic---knowledge-topics)
    - [`.project` - Dedicated Projects](#project---dedicated-projects)
    - [`.app` - Applications](#app---applications)
    - [:package: `.package` - Packages/Libraries](#package-package---packageslibraries)
    - [`.scaffold` - Scaffolds/Boilerplates](#scaffold---scaffoldsboilerplates)
    - [`.template` - Repository Templates](#template---repository-templates)
  - [Hierarchy Levels](#hierarchy-levels)
    - [:book: Level Guidelines](#book-level-guidelines)
  - [:file_folder: Directory Structure Example](#filefolder-directory-structure-example)
  - [Naming Conventions](#naming-conventions)
    - [Repository Names](#repository-names)
    - [Topic Names](#topic-names)
  - [:clipboard: Metadata Requirements](#clipboard-metadata-requirements)
    - [Fields](#fields)
  - [:file_folder: Git Structure](#filefolder-git-structure)
    - [Super-Repository](#super-repository)
    - [Submodules](#submodules)
  - [Decision Tree](#decision-tree)
    - [Which Suffix to Use?](#which-suffix-to-use)
  - [Common Patterns](#common-patterns)
    - [Multi-Component Project](#multi-component-project)
    - [Package with Example](#package-with-example)
    - [Topic with Related Projects](#topic-with-related-projects)
  - [Migration from Other Systems](#migration-from-other-systems)
    - [:file_folder: From Flat Structure](#filefolder-from-flat-structure)
    - [Adding Suffixes to Existing Repos](#adding-suffixes-to-existing-repos)
  - [Best Practices](#best-practices)
    - [Do's](#dos)
    - [Don'ts](#donts)
  - [Validation](#validation)
  - [:bulb: Examples from Real Organizations](#bulb-examples-from-real-organizations)
  - [Migrating Between Types](#migrating-between-types)
    - [Project → Package](#project-package)
    - [App → Package](#app-package)
  - [Tools and Automation](#tools-and-automation)

## :book: Table of content

- [Table of content](#table-of-content)
- [Overview](#overview)
- [Repository Suffixes](#repository-suffixes)
  - [`.topic` - Knowledge Topics](#topic---knowledge-topics)
  - [`.project` - Dedicated Projects](#project---dedicated-projects)
  - [`.app` - Applications](#app---applications)
  - [`.package` - Packages/Libraries](#package---packageslibraries)
  - [`.scaffold` - Scaffolds/Boilerplates](#scaffold---scaffoldsboilerplates)
  - [`.template` - Repository Templates](#template---repository-templates)
- [Hierarchy Levels](#hierarchy-levels)
  - [Level Guidelines](#level-guidelines)
- [Directory Structure Example](#directory-structure-example)
- [Naming Conventions](#naming-conventions)
  - [Repository Names](#repository-names)
  - [Topic Names](#topic-names)
- [Metadata Requirements](#metadata-requirements)
  - [Fields](#fields)
- [Git Structure](#git-structure)
  - [Super-Repository](#super-repository)
  - [Submodules](#submodules)
- [Decision Tree](#decision-tree)
  - [Which Suffix to Use?](#which-suffix-to-use)
- [Common Patterns](#common-patterns)
  - [Multi-Component Project](#multi-component-project)
  - [Package with Example](#package-with-example)
  - [Topic with Related Projects](#topic-with-related-projects)
- [Migration from Other Systems](#migration-from-other-systems)
  - [From Flat Structure](#from-flat-structure)
  - [Adding Suffixes to Existing Repos](#adding-suffixes-to-existing-repos)
- [Best Practices](#best-practices)
  - [Do's](#dos)
  - [Don'ts](#donts)
- [Validation](#validation)
- [Examples from Real Organizations](#examples-from-real-organizations)
- [Migrating Between Types](#migrating-between-types)
  - [Project → Package](#project-package)
  - [App → Package](#app-package)
- [Tools and Automation](#tools-and-automation)

## :clipboard: Overview

Chimera Lab uses a **suffix-based naming convention** to categorize repositories by their purpose and type. This enables:

- Clear identification of repository purpose
- Automated tooling and graph generation
- Template inheritance and management
- Hierarchical organization

## Repository Suffixes

### `.topic` - Knowledge Topics

**Purpose**: Organizational unit for related knowledge, study materials, or grouped repositories.

**Characteristics**:

- Can contain other repositories as submodules
- Groups related concepts
- May have nested sub-topics
- No executable code (usually)

**Examples**:

```
artificial-intelligence.topic/
    ├── machine-learning.topic/
    ├── natural-language-processing.topic/
    └── computer-vision.topic/

devops.topic/
    ├── docker.topic/
    └── kubernetes.topic/

security.topic/
    ├── network-security.topic/
    └── application-security.topic/
```

**When to Use**:

- Organizing knowledge areas
- Grouping related projects
- Creating documentation hierarchies
- Study/learning repositories

______________________________________________________________________

### `.project` - Dedicated Projects

**Purpose**: Complete project with dedicated repository and independent lifecycle.

**Characteristics**:

- Full application or service
- Has own development lifecycle
- May use templates
- Can be deployed independently
- Has dedicated documentation and planning

**Examples**:

```
chimera-lab-blog.project/
chimera-lab-store.project/
chimera-lab-chat.project/
chimera-lab-archives.project/
organizer.project/
```

**When to Use**:

- Complete applications
- Services or microservices
- Standalone projects with multiple components
- Projects with dedicated teams

______________________________________________________________________

### `.app` - Applications

**Purpose**: Standalone executable application or tool.

**Characteristics**:

- End-user facing
- Executable/deployable
- Has entry point (CLI, GUI, web server)
- May be distributed as package

**Examples**:

```
chimera-lab-cli.app/        # CLI tool
organizer.app/              # Desktop application
php-to-plantuml_vscode.app/ # VSCode extension
```

**When to Use**:

- Command-line tools
- Desktop applications
- Mobile apps
- VSCode extensions
- Browser extensions

______________________________________________________________________

### :package: `.package` - Packages/Libraries

**Purpose**: Reusable code library or package.

**Characteristics**:

- Importable by other projects
- Provides APIs/interfaces
- Not directly executable
- Versioned and distributable
- May be published to package registries

**Examples**:

```
chimera-lab-laravel.package/   # Laravel package
auth-utils.package/             # Authentication utilities
data-processing.package/        # Data processing library
```

**When to Use**:

- Shared code libraries
- Framework plugins
- Utility collections
- API clients
- Reusable components

______________________________________________________________________

### `.scaffold` - Scaffolds/Boilerplates

**Purpose**: Code generators and project scaffolding tools.

**Characteristics**:

- Generates code or project structure
- Provides boilerplate code
- May include CLI for generation
- Used to bootstrap new projects

**Examples**:

```
wordpress-plugin-abstraction.scaffold/
laravel-api-scaffold/
react-component-scaffold/
```

**When to Use**:

- Project generators
- Boilerplate code creators
- Template expansion tools
- Code generation utilities

______________________________________________________________________

### `.template` - Repository Templates

**Purpose**: GitHub repository template for creating new repositories.

**Characteristics**:

- GitHub template repository
- Defines structure and files
- Used via GitHub's template mechanism
- Versioned and tracked
- Applied with `cmr repo create`

**Examples**:

```
laravel_app.template/
repository.template/
python_cli.template/
react_app.template/
```

**When to Use**:

- Standard repository structures
- Reusable project patterns
- Organization-wide standards
- Starting points for new projects

______________________________________________________________________

## Hierarchy Levels

Organizations are structured hierarchically:

```
Level 0: Organization Root
    └── chimera-lab.org/

Level 1: Top-level Categories
    ├── administration.topic/
    ├── projects.topic/
    ├── original.topic/
    └── template.topic/

Level 2: Sub-categories or Projects
    ├── projects.topic/
    │   ├── chimera-lab-blog.project/
    │   └── chimera-lab-store.project/
    └── original.topic/
        ├── chimera-lab-cli.app/
        └── chimera-lab-laravel.package/

Level 3+: Deeper nesting
    └── administration.topic/
        └── linux-administration.topic/
            └── shell-scripting.topic/
```

### :book: Level Guidelines

- **Keep it shallow**: Prefer 2-3 levels maximum
- **Level 1**: Major categories (topics, projects, templates)
- **Level 2**: Specific projects or sub-topics
- **Level 3+**: Only when absolutely necessary

## :file_folder: Directory Structure Example

```
chimera-lab.org/                           # Organization root
│
├── .chimera-lab/                          # Organization metadata
│   ├── settings.json                      # Defaults for all repos
│   ├── meta.json                          # Organization info
│   └── rules.json                         # Organization-wide rules
│
├── projects.topic/                        # Level 1: Projects collection
│   ├── chimera-lab-blog.project/          # Level 2: Individual project
│   │   ├── .chimera-lab/
│   │   │   └── meta.json                  # Project metadata
│   │   ├── README.md
│   │   └── [project files]
│   │
│   └── chimera-lab-store.project/
│       └── ...
│
├── original.topic/                        # Level 1: Original code
│   ├── chimera-lab-cli.app/               # Level 2: CLI application
│   │   ├── .chimera-lab/
│   │   │   └── meta.json
│   │   ├── src/cmrlab/                    # Application code
│   │   └── pyproject.toml
│   │
│   ├── chimera-lab-laravel.package/       # Level 2: Package
│   │   └── ...
│   │
│   └── organizer.project/                 # Level 2: Project
│       └── ...
│
├── template.topic/                        # Level 1: Templates
│   ├── laravel_app.template/              # Level 2: Laravel template
│   │   ├── .chimera-lab/
│   │   │   ├── meta.json
│   │   │   └── template.json
│   │   └── [template files]
│   │
│   └── repository.template/               # Level 2: Base template
│       └── ...
│
└── administration.topic/                  # Level 1: Admin knowledge
    ├── linux-administration.topic/        # Level 2: Sub-topic
    │   └── ...
    └── windows-administration.topic/      # Level 2: Sub-topic
        └── ...
```

## Naming Conventions

### Repository Names

**Format**: `<name>.<suffix>`

**Rules**:

- Use lowercase
- Use hyphens for multi-word names: `chimera-lab-cli.app`
- Keep names descriptive but concise
- Avoid redundancy: `blog.project` not `blog-project.project`

**Examples**:

```
✓ chimera-lab-cli.app
✓ user-authentication.package
✓ react-dashboard.scaffold
✓ devops.topic

✗ ChimeraLabCLI.app         # Wrong case
✗ cli                        # Missing suffix
✗ my_project.project         # Underscores instead of hyphens
✗ blog-project.project       # Redundant "project"
```

### Topic Names

**Format**: `<category>.topic`

**Examples**:

```
artificial-intelligence.topic
network-security.topic
database-management.topic
frontend-development.topic
```

## :clipboard: Metadata Requirements

Every repository must have `.chimera-lab/meta.json`:

```json
{
  "name": "chimera-lab-cli.app",
  "template": "python_cli.template",
  "parent": "original.topic",
  "level": 2,
  "is_template": false,
  "is_planned": false
}
```

### Fields

| Field | Type | Description | Required | |-------|------|-------------|----------| | `name` | string | Repository name with suffix | Yes | | `template` | string | Template this repo uses | Yes | | `parent` | string | Parent topic/directory | Yes | | `level` | int | Hierarchical depth | Yes | | `is_template` | bool | Is this a template? | Yes | | `is_planned` | bool | Planned but not created? | No |

## :file_folder: Git Structure

### Super-Repository

The organization root is a Git super-repository:

```bash
cd chimera-lab.org
git submodule add <repo-url> projects.topic/new-project.project
```

### Submodules

Each repository is a Git submodule:

```

## .gitmodules

[submodule "projects.topic/chimera-lab-blog.project"]
    path = projects.topic/chimera-lab-blog.project
    url = https://github.com/chimera-lab/chimera-lab-blog
```

## Decision Tree

### Which Suffix to Use?

```
Is it a repository template?
├─ Yes → .template

Is it executable/runnable?
├─ Yes → Is it primarily a code library?
│   ├─ Yes → .package
│   └─ No → .app

Does it generate code?
├─ Yes → .scaffold

Is it a complete project?
├─ Yes → .project

Is it organizing other repos?
├─ Yes → .topic

Default → .topic
```

## Common Patterns

### Multi-Component Project

```
project-name.project/              # Main project repository
    ├── .chimera-lab/
    │   └── meta.json
    ├── frontend/                  # Frontend code (in same repo)
    ├── backend/                   # Backend code (in same repo)
    └── docs/                      # Documentation
```

### Package with Example

```
my-library.package/                # Package repository
    ├── src/                       # Package source code
    ├── examples/                  # Usage examples
    ├── tests/                     # Tests
    └── docs/                      # Documentation
```

### Topic with Related Projects

```
web-development.topic/
    ├── frontend-frameworks.topic/
    │   ├── react-starter.template/
    │   └── vue-starter.template/
    └── backend-apis.topic/
        ├── rest-api.template/
        └── graphql-api.template/
```

## Migration from Other Systems

### :file_folder: From Flat Structure

```
Before:
    ├── project1/
    ├── project2/
    └── tool1/

After:
    ├── projects.topic/
    │   ├── project1.project/
    │   └── project2.project/
    └── tools.topic/
        └── tool1.app/
```

### Adding Suffixes to Existing Repos

1. Rename repository: `blog` → `blog.project`
1. Add `.chimera-lab/meta.json`
1. Update `.gitmodules` if submodule
1. Run `cmr templates update` if using template

## Best Practices

### Do's

✓ Use consistent suffixes across organization ✓ Keep hierarchies shallow (2-3 levels) ✓ Add meta.json to all repositories ✓ Use templates for similar projects ✓ Document purpose in README ✓ Use topics to organize related work

### Don'ts

✗ Don't nest more than 4 levels deep ✗ Don't use underscores in names ✗ Don't mix naming conventions ✗ Don't skip metadata files ✗ Don't create topics for single repos ✗ Don't duplicate suffix in name

## Validation

Use CLI to validate structure:

```bash

## Check organization rules

cmr rules check

## Verify metadata

cmr docs check

## Generate graph to visualize

cmr graph all --output graphml
```

## :bulb: Examples from Real Organizations

```
chimera-lab.org/
    ├── projects.topic/              # Active projects
    ├── original.topic/              # Source code
    ├── template.topic/              # Templates
    ├── archive.topic/               # Archived projects
    ├── experiments.topic/           # Experimental work
    └── documentation.topic/         # Org documentation
```

## Migrating Between Types

### Project → Package

If a project becomes a reusable package:

1. Rename: `my-tool.project` → `my-tool.package`
1. Update meta.json template to package template
1. Restructure code for library use
1. Add setup.py/pyproject.toml for distribution
1. Publish to package registry

### App → Package

If an app's core becomes reusable:

Option 1: Split into two repos

- `my-tool.app` - CLI/GUI wrapper
- `my-tool-core.package` - Core functionality

Option 2: Keep as monorepo with both

## Tools and Automation

```bash

## Create from template

cmr repo create my-new-project.project --template python_project

## List all projects

cmr org projects

## List all topics

cmr org topics

## :file_folder: Graph organization structure

cmr graph all --output graphml

## Validate naming conventions

cmr rules check
```
