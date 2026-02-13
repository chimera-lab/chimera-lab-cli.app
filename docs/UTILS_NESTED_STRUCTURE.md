# :wrench: Utils Nested Structure Migration

**Version**: Post v0.3.0  
**Status**: Completed  
**Date**: 2024-01-XX

## :clipboard: Overview

Complete restructure of `cmr utils` commands from flat two-level structure to nested three-level hierarchy, separating statistical metrics from visual graphs with granular type-specific subcommands.

**Before (Flat Structure)**:
```bash
cmr utils graph template    # Mixed metrics and graphs
cmr utils graph repo
cmr utils graph docs
cmr utils graph agents
```

**After (Nested Structure)**:
```bash
# Metrics (statistics and counts)
cmr utils metric {object} {type}
  template: count, distribution
  repo: overview, levels, templates
  docs: overview, coverage
  agents: overview, list

# Graphs (visual generation)
cmr utils graph {object} {type}
  template: relation
  repo: hierarchy
  docs: structure
  agents: structure
```

## :target: Objectives Achieved

1. **Clear Separation**: Metrics (numbers) vs Graphs (visuals)
2. **Granular Control**: Multiple type-specific commands per object
3. **Extensibility**: Easy to add new types without breaking existing commands
4. **Consistency**: Same pattern across all utils subcommands
5. **Better UX**: Self-documenting command structure with clear hierarchy

## :building_construction: Architecture Changes

### Three-Level Nesting Pattern

**Level 1: Generation** (`graph` | `metric`)
- `metric`: Statistical counts, distributions, overviews (table/JSON output)
- `graph`: Visual graphs and trees (tree/dot/png/svg output)

**Level 2: Object** (`template` | `repo` | `docs` | `agents`)
- Groups related functionality by domain object
- Each object has its own Typer subgroup class

**Level 3: Type** (varies by object)
- Specific operation within object domain
- Template: `count`, `distribution`, `relation`
- Repo: `overview`, `levels`, `templates`, `hierarchy`
- Docs: `overview`, `coverage`, `structure`
- Agents: `overview`, `list`, `structure`, `relation`

### File Structure

```
src/cmrlab/commands/
├── graph.py          # Visual graph generation (refactored)
│   ├── TemplateGraph(typer.Typer)
│   │   └── relation()
│   ├── RepoGraph(typer.Typer)
│   │   └── hierarchy()
│   ├── DocsGraph(typer.Typer)
│   │   └── structure()
│   ├── AgentsGraph(typer.Typer)
│   │   └── structure()
│   └── Graph(typer.Typer)  # Main class
│
├── metric.py         # Statistical metrics (refactored)
│   ├── TemplateMetric(typer.Typer)
│   │   ├── count()
│   │   └── distribution()
│   ├── RepoMetric(typer.Typer)
│   │   ├── overview()
│   │   ├── levels()
│   │   └── templates()
│   ├── DocsMetric(typer.Typer)
│   │   ├── overview()
│   │   └── coverage()
│   ├── AgentsMetric(typer.Typer)
│   │   ├── overview()
│   │   └── list()
│   └── Metric(typer.Typer)  # Main class
│
└── utils.py          # Utils group registration
    ├── cache_app
    ├── metric_app
    └── graph_app
```

## :electric_plug: Technical Implementation

### Nested Typer Classes

Each object domain is a `typer.Typer` subclass that registers type commands:

```python
class TemplateMetric(typer.Typer):
    """Template-related statistical metrics."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.org_service = OrgService()
        
        # Register type commands
        self.command(name="count")(self.count)
        self.command(name="distribution")(self.distribution)
    
    def count(self, output: MetricOutputFormat = MetricOutputFormat.table) -> None:
        """Show basic template usage counts."""
        # Implementation
    
    def distribution(self, output: MetricOutputFormat = MetricOutputFormat.table) -> None:
        """Show template distribution statistics across repositories."""
        # Implementation
```

### Main Group Registration

The main `Metric` or `Graph` class uses `add_typer()` to register object subgroups:

```python
class Metric(typer.Typer):
    """Statistical metrics and counts for organization analytics.
    
    Three-level structure: cmr utils metric {object} {type}
    """
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        
        # Register object subgroups
        self.add_typer(
            TemplateMetric(name="template", help="Template metrics"),
            name="template"
        )
        self.add_typer(
            RepoMetric(name="repo", help="Repository metrics"),
            name="repo"
        )
        # ... etc
```

### Module Export

Each module exports a single instance for CLI registration:

```python
# Create instance for CLI registration
metric = Metric(
    name="metric",
    invoke_without_command=True,
    no_args_is_help=True,
    help="Statistical metrics and counts"
)
```

## :books: Command Reference

### Metric Commands (Statistical)

#### Template Metrics
```bash
# Basic counts
cmr utils metric template count
cmr utils metric template count --output json

# Distribution statistics
cmr utils metric template distribution
cmr utils metric template distribution --output json
```

**Output**: Table or JSON with counts (no visual graphs)

#### Repository Metrics
```bash
# Overview stats
cmr utils metric repo overview

# Distribution by hierarchy level
cmr utils metric repo levels

# Distribution by template type
cmr utils metric repo templates --output json
```

**Output**: Table or JSON with numerical statistics

#### Documentation Metrics
```bash
# Basic overview
cmr utils metric docs overview

# Coverage by directory
cmr utils metric docs coverage
cmr utils metric docs coverage /path/to/repo
```

**Output**: Markdown file counts by directory

#### Agent Metrics
```bash
# Overview stats
cmr utils metric agents overview

# List all agents
cmr utils metric agents list --output json
```

**Output**: Agent file counts and listings

### Graph Commands (Visual)

#### Template Graphs
```bash
# Show template→repo relationships
cmr utils graph template relation --output tree
cmr utils graph template relation --output dot > template.dot
cmr utils graph template relation --output png --file template.png
cmr utils graph template relation --output svg --file template.svg
```

**Output**: Visual tree or Graphviz DOT/PNG/SVG

#### Repository Graphs
```bash
# Show parent-child hierarchy
cmr utils graph repo hierarchy --output tree
cmr utils graph repo hierarchy --output dot
cmr utils graph repo hierarchy --filter ".app" --output png --file app-repos.png
```

**Output**: Visual repository hierarchy

#### Documentation Graphs
```bash
# Show directory structure
cmr utils graph docs structure --output tree
cmr utils graph docs structure --output svg --file docs.svg
```

**Output**: Visual directory tree

#### Agent Graphs
```bash
# Show agent organization
cmr utils graph agents structure --output tree
cmr utils graph agents structure --output dot

# Show agent/prompt/knowledge/doc relationships (PlantUML)
cmr utils graph agents relation > relationships.puml
```

**Output**: Visual agent file structure or PlantUML relationship diagram

## :repeat: Migration Guide

### For Users

**Old Command** → **New Command**

Metrics (statistical output):
```bash
# Template metrics
cmr utils graph template              → cmr utils metric template distribution

# Repository metrics (overview)
(no direct equivalent)                → cmr utils metric repo overview

# Repository metrics (by level)
(no direct equivalent)                → cmr utils metric repo levels

# Documentation counts
(no direct equivalent)                → cmr utils metric docs overview

# Agent counts
(no direct equivalent)                → cmr utils metric agents overview
```

Graphs (visual output):
```bash
# Template relations
cmr utils graph template --output tree → cmr utils graph template relation --output tree

# Repository hierarchy
cmr utils graph repo --output tree     → cmr utils graph repo hierarchy --output tree

# Documentation structure
cmr utils graph docs --output tree     → cmr utils graph docs structure --output tree

# Agent structure
cmr utils graph agents --output tree   → cmr utils graph agents structure --output tree
```

### For Developers

**Adding New Metric Types**:
```python
# 1. Add method to appropriate class (e.g., TemplateMetric)
def my_new_metric(self, output: MetricOutputFormat = MetricOutputFormat.table) -> None:
    """Description of new metric."""
    # Implementation

# 2. Register in __init__
self.command(name="my-new-metric")(self.my_new_metric)
```

**Adding New Graph Types**:
```python
# 1. Add method to appropriate class (e.g., TemplateGraph)
def my_new_graph(
    self,
    output: GraphOutputFormat = GraphOutputFormat.tree,
    file: Optional[Path] = None
) -> None:
    """Description of new graph."""
    # Implementation

# 2. Register in __init__
self.command(name="my-new-graph")(self.my_new_graph)
```

**Adding New Objects**:
```python
# 1. Create new class
class NewObjectMetric(typer.Typer):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.command(name="type1")(self.type1)
    
    def type1(self, output: MetricOutputFormat = MetricOutputFormat.table) -> None:
        # Implementation

# 2. Register in main Metric class
self.add_typer(
    NewObjectMetric(name="newobject", help="NewObject metrics"),
    name="newobject"
)
```

## :check_mark: Testing

### Verification Commands

Test help output at all three levels:
```bash
# Level 1: Generation
cmr utils metric --help
cmr utils graph --help

# Level 2: Object
cmr utils metric template --help
cmr utils metric repo --help
cmr utils graph template --help
cmr utils graph repo --help

# Level 3: Type
cmr utils metric template count --help
cmr utils metric repo overview --help
cmr utils graph template relation --help
cmr utils graph repo hierarchy --help
```

Test actual execution:
```bash
# Metrics
cmr utils metric template count
cmr utils metric template distribution --output json
cmr utils metric repo overview
cmr utils metric repo levels

# Graphs
cmr utils graph template relation --output tree
cmr utils graph repo hierarchy --output tree
cmr utils graph docs structure --output tree
```

### Expected Output

**Metric Commands**: Rich tables or JSON with numerical data
**Graph Commands**: Rich trees or Graphviz DOT/PNG/SVG files

## :package: Dependencies

No new dependencies required for metric commands.

Graph commands now use Graphviz:
```toml
[project]
dependencies = [
    "graphviz>=0.20.3",  # Added for DOT/PNG/SVG generation
]
```

## :warning: Breaking Changes

**Breaking**: Old flat commands removed entirely:
```bash
# REMOVED (breaking change)
cmr utils graph template
cmr utils graph repo
cmr utils graph docs
cmr utils graph agents

# REPLACED WITH (new structure)
cmr utils metric template {count|distribution}
cmr utils metric repo {overview|levels|templates}
cmr utils graph template relation
cmr utils graph repo hierarchy
```

**Rationale**: Pre-release status (no version commitment) allows breaking changes to improve architecture.

## :bulb: Benefits

1. **Clarity**: Clear distinction between metrics (numbers) and graphs (visuals)
2. **Discoverability**: Self-documenting command structure with help at each level
3. **Extensibility**: Easy to add new types without affecting existing commands
4. **Consistency**: Uniform pattern across all utils subcommands
5. **Granularity**: Fine-grained control over specific operations
6. **Type Safety**: Each command has strongly typed parameters
7. **Help Text**: Rich help output at all three levels of nesting

## :rocket: Future Enhancements

1. **Metric Types**:
   - Template: `usage`, `evolution` (historical changes)
   - Repo: `activity`, `health` (metrics)
   - Docs: `quality`, `completeness` (validation scores)
   - Agents: `status`, `dependencies` (relationships)

2. **Graph Types**:
   - Template: `usage`, `inheritance` (template chains)
   - Repo: `dependencies`, `network` (cross-repo links)
   - Docs: `links`, `flow` (document relationships)
   - Agents: `workflow` (agent interactions) - **relation implemented (PlantUML)**

3. **Output Formats**:
   - Metric: Add `csv`, `markdown` formats
   - Graph: Add `mermaid`, `ascii-art` formats

4. **Interactive Mode**:
   - `cmr utils metric interactive` - TUI browser
   - `cmr utils graph interactive` - Visual graph explorer

## :memo: Documentation Updates

Updated files:
- [CLI_REFERENCE.md](../CLI_REFERENCE.md) - Command reference with examples
- [.github/copilot-instructions.md](../.github/copilot-instructions.md) - Project structure and command groups
- [UTILS_NESTED_STRUCTURE.md](./UTILS_NESTED_STRUCTURE.md) - This migration guide

## :link: Related Documents

- [SERVICE_LAYER_ARCHITECTURE.md](./SERVICE_LAYER_ARCHITECTURE.md) - OrgService used by both metric and graph
- [CLI_GUIDELINES.md](./CLI_GUIDELINES.md) - Coding standards for commands
- [ARCHITECTURE.md](./ARCHITECTURE.md) - Overall CLI architecture

---

**Migration completed**: ✅ All commands refactored and tested  
**Backward compatibility**: ❌ Breaking changes (pre-release)  
**Documentation**: ✅ All guides updated
