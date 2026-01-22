# Hierarchical Configuration System

## :book: Table of Contents

- [Hierarchical Configuration System](#hierarchical-configuration-system)
  - [Overview](#overview)
  - [Architecture](#architecture)
    - [Níveis de Configuração (em ordem de prioridade)](#níveis-de-configuração-em-ordem-de-prioridade)
  - [Services](#services)
    - [GroupResolutionService](#groupresolutionservice)
    - [MetadataService (Enhanced)](#metadataservice-enhanced)
  - [Data Structure](#data-structure)
    - [Organization meta.json (`/org-root/.chimera-lab/meta.json`)](#organization-metajson-org-rootchimera-labmetajson)
    - [Repository meta.json (`.chimera-lab/meta.json`)](#repository-metajson-chimera-labmetajson)
    - [Repository settings.json (`.chimera-lab/settings.json`)](#repository-settingsjson-chimera-labsettingsjson)
  - [Resolution Logic](#resolution-logic)
    - [Labels](#labels)
    - [Milestones](#milestones)
    - [Issues](#issues)
  - [Usage in Commands](#usage-in-commands)
    - [Example: Loading labels with hierarchy](#example-loading-labels-with-hierarchy)
    - [Example: Creating issues from org templates](#example-creating-issues-from-org-templates)
  - [ConfigService Integration](#configservice-integration)
  - [Future Enhancements](#future-enhancements)
  - [See Also](#see-also)

## Overview

O sistema de configuração hierárquica permite que repositórios herdem configurações da organização e as sobrescrevam conforme necessário.

## Architecture

### Níveis de Configuração (em ordem de prioridade)

1. **Organization Defaults** (`/home/lab/Desktop/chimera-lab.org/.chimera-lab/meta.json`)

   - Grupos de configuração em `groups`:
     - `groups.labels` - Grupos de labels por categoria
     - `groups.milestones` - Grupos de milestones por fase
     - `groups.issues` - Grupos de issue templates

1. **Repository meta.json** (`.chimera-lab/meta.json`)

   - Referências a grupos org: `issues.org: ["default", "app"]`
   - Dados locais: `issues.local: [...]`
   - Labels locais: `labels: {...}`
   - Milestones locais: `milestones: {...}`

1. **Repository settings.json** (`.chimera-lab/settings.json`)

   - Sobrescreve configurações específicas
   - Customizações por repositório

## Services

### GroupResolutionService

Resolve referências a grupos organizacionais para dados concretos.

**Localização**: `src/cmrlab/services/group_resolution_service.py`

**Métodos principais**:

- `resolve_label_groups(group_names: List[str]) -> List[LabelState]`
- `resolve_milestone_groups(group_names: List[str]) -> List[MilestoneState]`
- `resolve_issue_groups(group_names: List[str]) -> List[LocalIssueModel]`
- `load_settings_overrides(repo_path: Path) -> Dict[str, Any]`

**Exemplo**:

```python
from pathlib import Path
from cmrlab.services.group_resolution_service import GroupResolutionService

# Initialize with org root
org_root = Path("/home/lab/Desktop/chimera-lab.org")
service = GroupResolutionService(org_root)

# Resolve label groups
labels = service.resolve_label_groups(["default", "app"])
# Returns: List[LabelState] with all labels from "default" and "app" groups

# Resolve milestone groups
milestones = service.resolve_milestone_groups(["default", "project"])
# Returns: List[MilestoneState] with all milestones from groups

# Resolve issue groups
issues = service.resolve_issue_groups(["default", "app"])
# Returns: List[LocalIssueModel] with all issues from groups
```

### MetadataService (Enhanced)

Gerencia meta.json e integra resolução de grupos.

**Localização**: `src/cmrlab/services/metadata_service.py`

**Novos métodos**:

- `resolve_label_groups(group_names) -> LabelStateCollection`
- `resolve_milestone_groups(group_names) -> MilestoneStateCollection`
- `resolve_issue_groups(group_names) -> List[LocalIssueModel]`
- `get_effective_labels() -> LabelStateCollection` (org + local + settings)
- `get_effective_milestones() -> MilestoneStateCollection`
- `get_effective_issues() -> IssueCollection` (org groups resolved + local)

**Exemplo**:

```python
from pathlib import Path
from cmrlab.services.metadata_service import MetadataService

# Initialize with repo path
repo_path = Path("/home/lab/Desktop/chimera-lab.org/original.topic/chimera-lab-cli.app")
service = MetadataService(repo_path)

# Get effective configuration (org + local + settings)
labels = service.get_effective_labels()
milestones = service.get_effective_milestones()
issues = service.get_effective_issues()

# Resolve specific org groups
app_labels = service.resolve_label_groups(["app", "priority"])
```

## Data Structure

### Organization meta.json (`/org-root/.chimera-lab/meta.json`)

```json
{
  "repo": {
    "name": "template.topic"
  },
  "org": {
    "name": "chimera-lab"
  },
  "groups": {
    "labels": {
      "default": [
        {"name": "bug", "color": "d73a4a", "description": "Something isn't working"},
        {"name": "enhancement", "color": "a2eeef", "description": "New feature"}
      ],
      "app": [
        {"name": "ui", "color": "e99695", "description": "User interface"},
        {"name": "backend", "color": "5319e7", "description": "Server logic"}
      ],
      "priority": [
        {"name": "priority:critical", "color": "b31d28", "description": "Urgent"},
        {"name": "priority:high", "color": "d93f0b", "description": "High priority"}
      ]
    },
    "milestones": {
      "default": [
        {"title": "1 - Planning", "state": "open"},
        {"title": "2 - Implementation", "state": "open"}
      ]
    },
    "issues": {
      "default": [
        {"title": "Setup repository", "labels": ["enhancement"]}
      ]
    }
  }
}
```

### Repository meta.json (`.chimera-lab/meta.json`)

```json
{
  "repo": {
    "name": "chimera-lab-cli.app",
    "template": "app.template",
    "type": "app"
  },
  "org": {
    "name": "chimera-lab"
  },
  "issues": {
    "org": ["default", "app"],  // Referencias a grupos org
    "local": [                  // Issues locais
      {
        "id": 1,
        "title": "Implement feature X",
        "labels": ["enhancement", "app"]
      }
    ]
  },
  "labels": {
    "version": 1,
    "updated_at": "2026-01-05T12:00:00Z",
    "labels": [
      // Labels locais que sobrescrevem ou complementam org groups
      {"name": "cli-specific", "color": "ff6347", "description": "CLI only"}
    ]
  },
  "milestones": {
    "version": 1,
    "updated_at": "2026-01-05T12:00:00Z",
    "milestones": [
      // Milestones locais
      {"local_id": 1, "title": "v0.3.0", "state": "open"}
    ]
  }
}
```

### Repository settings.json (`.chimera-lab/settings.json`)

```json
{
  "labels": ["default", "app", "priority"],
  "milestones": ["default"],
  "custom_variables": {
    "repo_name": "chimera-lab-cli",
    "version": "0.3.0"
  }
}
```

## Resolution Logic

### Labels

1. Se `meta.json` tem `labels.labels` → usa labels locais
1. Se `settings.json` tem `labels: [...]` → resolve esses grupos e merge com locais
1. Org groups são resolvidos via `GroupResolutionService`

### Milestones

1. `meta.json milestones.milestones` → milestones locais
1. `settings.json milestones: [...]` → resolve grupos e merge
1. Org groups resolvidos via `GroupResolutionService`

### Issues

1. `meta.json issues.org: ["default", "app"]` → resolve grupos org
1. `meta.json issues.local: [...]` → issues locais do repositório
1. Final collection = org resolved + local

## Usage in Commands

### Example: Loading labels with hierarchy

```python
from pathlib import Path
from cmrlab.services.metadata_service import MetadataService

repo_path = Path.cwd()
service = MetadataService(repo_path)

# Get all effective labels (org groups + local + settings)
labels = service.get_effective_labels()

# Or resolve specific org groups
app_labels = service.resolve_label_groups(["app", "priority"])

# Save after modifications
service.save_labels(labels)
```

### Example: Creating issues from org templates

```python
from cmrlab.services.metadata_service import MetadataService

service = MetadataService(Path.cwd())

# Get issues with org groups resolved
issues = service.get_effective_issues()

# issues.local contains both:
# - Issues from org groups (referenced in issues.org)
# - Local repository issues
```

## ConfigService Integration

O `ConfigService` (`src/cmrlab/services/config_service.py`) gerencia configurações em um nível mais alto:

- `load_org_config()` - Carrega configuração da organização
- `load_repo_config()` - Carrega configuração do repositório
- `find_org_root()` - Encontra root da organização
- `find_repo_root()` - Encontra root do repositório

**Workflow recomendado**:

1. Use `ConfigService` para localizar org/repo roots
1. Use `MetadataService` para acessar meta.json e resolver grupos
1. Use `GroupResolutionService` quando precisar apenas resolver grupos específicos

## Future Enhancements

- [ ] Cache de grupos resolvidos para performance
- [ ] Validação de referências de grupos (avisar se grupo não existe)
- [ ] Merge inteligente de labels duplicadas (por nome)
- [ ] Settings.json pode sobrescrever campos específicos de labels/milestones
- [ ] CLI commands para visualizar configuração efetiva: `cmr config show --effective`

## See Also

- [system.knowledge.md](../.github/knowledge/system.knowledge.md) - Arquitetura do sistema
- [repository.knowledge.md](../.github/knowledge/repository.knowledge.md) - Gestão de repositórios
- [CONFIG_REFACTORING.md](../docs/CONFIG_REFACTORING.md) - Refatoração de configuração
