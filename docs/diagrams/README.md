# :file_folder: Architecture Diagrams - chimera-lab-cli

## :book: Table of Contents

- [:file_folder: Architecture Diagrams - chimera-lab-cli](./#file_folder-architecture-diagrams-chimera-lab-cli)
  - [:loudspeaker: 📖 Introduction](./#loudspeaker-introduction)
  - [:page_facing_up: Files](./#page_facing_up-files)
    - [:page_facing_up: 1. **index.puml** - Architecture Overview 🗺️](./#page_facing_up-1-indexpuml-architecture-overview)
    - [:page_facing_up: 2. **types.puml** - Data Models (Zod + TypeScript Types) 📦](./#page_facing_up-2-typespuml-data-models-zod-typescript-types)
    - [:page_facing_up: 3. **core.puml** - Core Infrastructure ⚙️](./#page_facing_up-3-corepuml-core-infrastructure)
    - [:page_facing_up: 4. **services.puml** - Services Layer 🏗️](./#page_facing_up-4-servicespuml-services-layer)
    - [:page_facing_up: 5. **commands.puml** - CLI Layer 🖥️](./#page_facing_up-5-commandspuml-cli-layer)
    - [:page_facing_up: 6. **validators-fixers.puml** - Validation & Fixing 🔍](./#page_facing_up-6-validators-fixerspuml-validation-fixing)
  - [:keyboard: Usage](./#keyboard-usage)
    - [:keyboard: Generate PNG/SVG](./#keyboard-generate-pngsvg)
    - [:keyboard: View in VS Code](./#keyboard-view-in-vs-code)
    - [:keyboard: Online Viewer](./#keyboard-online-viewer)
  - [:books: References](./#books-references)
    - [:books: I want to understand](./#books-i-want-to-understand)
    - [:books: I want to add](./#books-i-want-to-add)
  - [:telescope: Overview](./#telescope-overview)
    - [:telescope: Layered Architecture (Top-Down)](./#telescope-layered-architecture-top-down)
    - [:telescope: Configuration Hierarchy](./#telescope-configuration-hierarchy)
    - [:telescope: Template System](./#telescope-template-system)
    - [:telescope: Markdown Processing (AST-based)](./#telescope-markdown-processing-ast-based)
  - [:notebook: Notes](./#notebook-notes)

## :loudspeaker: 📖 Introduction

This is a **modular architecture documentation** split into 7 diagrams:

1. **Start with `index.puml`** - High-level overview showing how all layers connect
2. **Dive into specific layers** - Each diagram shows detailed classes/methods for one layer
3. **Follow the dependencies** - Arrows show which layer uses which (top-down architecture)

```carbon
     CLI Layer (commands.puml)
           ↓ uses
    Services Layer (services.puml)
           ↓ uses
  Core Infrastructure (core.puml)
           ↓ operates on
     Data Models (types.puml)
```

**Validation & Fixing** (`validators-fixers.puml`) is a separate concern that integrates with Core and CLI.

***

## :page_facing_up: Files

### :page_facing_up: 1. **index.puml** - Architecture Overview 🗺️

**Start here! High-level view of all layers and their relationships.**

Shows:

- 5 main layers (CLI, Services, Core, Types, Validators)
- Dependencies between layers
- Statistics (28 namespaces, 150+ classes, 200+ methods)
- Links to detailed diagrams

**When to use**:

- Understanding the overall architecture
- Explaining the system to new developers
- Planning where new features belong

***

### :page_facing_up: 2. **types.puml** - Data Models (Zod + TypeScript Types) 📦

**All Zod schemas and TypeScript data models.**

Covers **11 namespaces**:

- `types.metadata` - ConsolidatedMetadata, RepoMetadata, OrgMetadata (9 classes)
- `types.config` - OrgConfig, RepoConfig, EffectiveConfig (15+ classes)
- `types.github` - IssueModel, LabelModel, MilestoneModel (8 classes)
- `types.state` - StateStatus, BaseState, SyncResult (12 classes)
- `types.agents` - AgentDocument, PromptDocument, KnowledgeDocument (27 classes)
- `types.variables` - Variable, VariableContext, SubstitutionResult (10 classes)
- `types.template_rules` - ValidationRules, MarkdownRules (11 classes)
- `types.markdown` - Header, CodeBlock, Link (4 dataclasses)
- `types.repository` - RepoModel (1 class)
- `types.validation` - ValidationMessage, BaseEntityValidation (10 classes)
- `types.service_models` - TemplateDetectionResult, OrgStatsResult (10 classes)

**When to use**:

- Understanding data structures
- Adding new Zod schemas/TypeScript types
- Checking field names and types

***

### :page_facing_up: 3. **core.puml** - Core Infrastructure ⚙️

**Reusable utilities and infrastructure components.**

Covers **5 namespaces**:

- `core.path` - PathResolver (11 static methods for path discovery)
- `core.markdown` - MarkdownASTParser (AST parsing), ASTCache (content-hash caching)
- `core.headers` - TypedHeadersRegistry (31 typed headers, v0.4.0+)
- `core.metadata` - Helper functions (load/save metadata)
- `core.cache` - CacheManager (general-purpose caching)

**Key Features**:

- AST-based markdown parsing (replaces \~300 lines of regex)
- Content-based caching (\~6x speedup)
- 31 typed headers with emoji shortcodes
- Path discovery with caching

**When to use**:

- Understanding how markdown parsing works
- Adding new core utilities
- Checking path resolution logic

***

### :page_facing_up: 4. **services.puml** - Services Layer 🏗️

**Business logic and orchestration.**

Covers **6 namespaces**:

- `services.config` - ConfigService, SettingsService, MetadataService (3 services)
- `services.template` - TemplateService (template discovery/sync)
- `services.github` - IssueService, LabelService, MilestoneService (4 services)
  - `services.backends` - GitHubCLIBackend, GitHubAPIBackend (pluggable GitHub integration)
- `services.repository` - OrgService, RepositoryService, GitClient (3 services)
- `services.documents` - KnowledgeService, GroupResolutionService, SubmoduleService (3 services)
- `services.registry` - ServiceRegistry (dependency injection)

**Key Patterns**:

- Backend abstraction (GitHub CLI vs API)
- Configuration hierarchy (org defaults, repo overrides)
- Template synchronization
- Dependency injection (ServiceRegistry)

**When to use**:

- Understanding business logic
- Adding new services
- Checking GitHub integration

***

### :page_facing_up: 5. **commands.puml** - CLI Layer 🖥️

**Commander.js command groups (thin orchestration layer).**

Covers **8 command groups** (60+ commands):

- `commands.repo` - Repository management (20+ commands)
- `commands.config` - Configuration (9 commands)
- `commands.docs` - Documentation validation/fixing (24+ commands)
- `commands.org` - Organization operations (4 commands)
- `commands.utils` - Utilities (4 commands)
- `commands.wd` - Working directory navigation (3 commands)
- `commands.submodules` - Submodule operations (4 commands)
- `commands.ls` - File listing (1 command)

**Pattern**: Commands are **thin orchestrators** that delegate to services and format output with Rich.

**When to use**:

- Understanding CLI structure
- Adding new commands
- Checking command arguments/options

***

### :page_facing_up: 6. **validators-fixers.puml** - Validation & Fixing 🔍

**17 validators and automated fixing.**

Covers:

- **BaseValidator** - Abstract base with AST integration
- **17 Validators**:
  - Markdown Structure: LinkValidator, HeaderValidator, TOCValidator, CodeBlockFormatValidator, StrictSectionValidator
  - Emoji & Typed Headers: TypedHeaderValidator (v0.4.0+), EmojiFormatValidator, EmojiPrefixValidator
  - Lists: OrderedListValidator
  - Files: TemplateFileValidator, SubmodulesValidator
  - Metadata: MetadataValidator
  - Integration: DocsValidator (coordinator), MarkdownLintValidator
- **MarkdownFixer** - 4 automated fix methods

**Key Features**:

- AST-based validation (\~6x faster with cache)
- TypedHeaderValidator enforces 31 typed headers (v0.4.0+)
- Dry-run mode for safe fixes
- Integrated with `cmr docs check/fix`

**When to use**:

- Understanding validation rules
- Adding new validators
- Checking fix logic

***

## :keyboard: Usage

### :keyboard: Generate PNG/SVG

```bash
# Install PlantUML
sudo apt install plantuml  # or: brew install plantuml

# Generate all diagrams
cd docs/diagrams
plantuml -tpng *.puml
plantuml -tsvg *.puml
```

### :keyboard: View in VS Code

Install extension: **jebbs.plantuml**

Open any `.puml` file and press `Alt+D` to preview.

### :keyboard: Online Viewer

Paste `.puml` content at: <http://www.plantuml.com/plantuml/uml/>

***

## :books: References

### :books: I want to understand

| Topic                          | Start with                        | Then check                   |
| ------------------------------ | --------------------------------- | ---------------------------- |
| **Overall architecture**       | `index.puml`                      | All other diagrams           |
| **Data structures**            | `types.puml`                      | -                            |
| **How markdown parsing works** | `core.puml`                       | `validators-fixers.puml`     |
| **Business logic**             | `services.puml`                   | -                            |
| **CLI commands**               | `commands.puml`                   | `services.puml`              |
| **Validation rules**           | `validators-fixers.puml`          | `core.puml`                  |
| **GitHub integration**         | `services.puml` (backends)        | `types.puml` (models)        |
| **Template system**            | `services.puml` (TemplateService) | `types.puml` (TemplateRules) |
| **Configuration hierarchy**    | `services.puml` (ConfigService)   | `types.puml` (config)        |

### :books: I want to add

| Feature                 | Check diagrams             | Key classes             |
| ----------------------- | -------------------------- | ----------------------- |
| **New CLI command**     | `commands.puml`            | CLI, \*Commands classes |
| **New service**         | `services.puml`            | ServiceRegistry         |
| **New Zod schema/type** | `types.puml`               | -                       |
| **New validator**       | `validators-fixers.puml`   | BaseValidator           |
| **New core utility**    | `core.puml`                | -                       |
| **GitHub operation**    | `services.puml` (backends) | GitHubOperationsService |

***

## :telescope: Overview

### :telescope: Layered Architecture (Top-Down)

```carbon
CLI Commands (Commander.js)          → Thin orchestration, formatted output
    ↓ delegates to
Services (Business Logic)      → GitHub sync, config merging, template sync
    ↓ uses utilities from
Core Infrastructure           → AST parsing, path discovery, caching
    ↓ operates on
Type Models (Zod + TS)              → Data validation, type safety
```

### :telescope: Configuration Hierarchy

```gas
.chimera-lab/settings.json  (org level - defaults)
    ↓ merged with
.chimera-lab/settings.json  (repo level - overrides)
    ↓ produces
Effective Configuration     (runtime merge, repo wins)
```

### :telescope: Template System

```gas
meta.json (template: "repository.template")
    ↓ references
.chimera-lab/.template/     (git submodule)
    ↓ syncs to
Repository root             (template files copied)
```

### :telescope: Markdown Processing (AST-based)

```text
Content → MarkdownASTParser.parse()
    ↓
Tokens (cached by SHA256)
    ## :book: 🔗 References
Extract: Headers, Links, CodeBlocks
    ## :book: Notes
Validators use extracted elements
    ↓
Fixers modify content (AST-aware)
```

## :notebook: Notes

- **Namespaces**: 28
- **Classes**: 150+
- **Methods**: 200+
- **Commands**: 60+
- **Validators**: 17
- **Services**: 15+
- **Typed Headers**: 31 (v0.4.0+)

**Fidelity**: 100% - All classes, methods, and relationships documented with full signatures.
