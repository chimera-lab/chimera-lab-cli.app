# Configuration Examples

Este diretório contém exemplos de configuração para o sistema hierárquico org-wide + repo-specific.

## Estrutura

### Organization-Wide Configs (`org-config/`)

Armazenados no root repository da organização em `.chimera-lab/org-config/`:

- **`labels.json`** - Grupos nomeados de labels (default, app, ui, priority)
- **`milestones.json`** - Grupos nomeados de milestones (default, project, sprints)
- **`issues.json`** - Grupos nomeados de issue templates (default, templates, app)

Cada grupo contém uma lista de definições que podem ser referenciadas por repositórios.

### Repository Config (`hierarchical-repo-config.json`)

Armazenado em cada repositório em `.chimera-lab/config/hierarchical.json`:

```json
{
  "org": {
    "labels": ["default", "app"],
    "milestones": ["default"],
    "issues": []
  },
  "repo": {
    "labels": [...],
    "milestones": [...],
    "issues": [...]
  }
}
```

## Fluxo de Trabalho

### 1. Setup Org-Wide Configs (Uma vez no root repo)

```bash
# No root repository da organização
mkdir -p .chimera-lab/org-config
cp examples/org-config/*.json .chimera-lab/org-config/

# Commit
git add .chimera-lab/org-config
git commit -m "feat: add org-wide config groups"
```

### 2. Setup Repository Config

```bash
# Em qualquer repositório da organização
cmr repo config setup-hierarchical

# Editar para referenciar grupos org
cmr repo config edit-hierarchical
```

### 3. Validar e Visualizar

```bash
# Validar referências
cmr repo config validate-hierarchical

# Ver configuração final merged
cmr repo config show-merged
```

### 4. Usar na Criação de Issues/Labels/Milestones

```bash
# Comandos create usarão automaticamente merged config
cmr repo labels create
cmr repo milestones create
cmr repo issues create
```

## Grupos de Exemplo

### Labels

- **default**: bug, enhancement, documentation, good first issue, help wanted, question, wontfix
- **app**: ui, backend, deploy, testing, performance
- **ui**: design, ux, a11y, responsive
- **priority**: critical, high, medium, low

### Milestones

- **default**: v1.0.0, v1.1.0, v2.0.0 (releases)
- **project**: Planning, Development, Testing, Launch (phases)
- **sprints**: Sprint 1, Sprint 2, Sprint 3 (iterations)

### Issues

- **default**: Setup repo, Create README, Configure CI/CD
- **templates**: Bug Report, Feature Request, Question
- **app**: Auth, Dashboard UI, Test suite

## Vantagens

✅ **DRY**: Define uma vez, usa em todos os repos\
✅ **Consistência**: Mesmas labels/milestones em toda organização\
✅ **Flexibilidade**: Repos podem adicionar items específicos\
✅ **Validação**: CLI valida referências a grupos org\
✅ **Merge automático**: Transparente nos comandos `create`
