# Config Commands Refactoring

## :book: Table of Contents

- [Config Commands Refactoring](#config-commands-refactoring)
  - [:white\_check\_mark: Refatoração Completa](#white_check_mark-refatoração-completa)
  - [:arrows\_counterclockwise: Mudanças](#arrows_counterclockwise-mudanças)
    - [Antes (Estrutura Antiga)](#antes-estrutura-antiga)
    - [Depois (Nova Estrutura)](#depois-nova-estrutura)
  - [:package: Implementação](#package-implementação)
    - [1. app.py](#1-apppy)
    - [2. commands/org.py](#2-commandsorgpy)
    - [3. commands/repo.py](#3-commandsrepopy)
  - [:sparkles: Funcionalidades](#sparkles-funcionalidades)
    - [Comandos Org Config](#comandos-org-config)
      - [`cmr org config init`](#cmr-org-config-init)
      - [`cmr org config show`](#cmr-org-config-show)
      - [`cmr org config validate`](#cmr-org-config-validate)
    - [Comandos Repo Config](#comandos-repo-config)
      - [`cmr repo config init`](#cmr-repo-config-init)
      - [`cmr repo config show`](#cmr-repo-config-show)
      - [`cmr repo config validate`](#cmr-repo-config-validate)
  - [:file\_folder: Estrutura de Arquivos](#file_folder-estrutura-de-arquivos)
    - [Config da Organização](#config-da-organização)
    - [Config do Repositório](#config-do-repositório)
  - [:zap: Exemplos de Uso](#zap-exemplos-de-uso)
    - [Setup Inicial de Organização](#setup-inicial-de-organização)
    - [Setup de Novo Repositório](#setup-de-novo-repositório)
    - [Visualização Avançada](#visualização-avançada)
  - [:electric\_plug: Integração com Outros Comandos](#electric_plug-integração-com-outros-comandos)
    - [Walker Integration](#walker-integration)
    - [Config Types](#config-types)
    - [Console Utils](#console-utils)
  - [:construction: Arquivo Obsoleto](#construction-arquivo-obsoleto)
  - [:books: Próximos Passos](#books-próximos-passos)
  - [:test\_tube: Testing](#test_tube-testing)
    - [Comandos Testados](#comandos-testados)
    - [Coverage](#coverage)
  - [:link: Relacionado](#link-relacionado)
  - [:checkered\_flag: Conclusão](#checkered_flag-conclusão)

## :white_check_mark: Refatoração Completa

Refatorei os comandos de configuração de `cmr config org/repo` para `cmr org config` e `cmr repo config`, tornando a estrutura mais intuitiva e seguindo a hierarquia natural dos comandos.

## :arrows_counterclockwise: Mudanças

### Antes (Estrutura Antiga)

```bash
cmr config org init
cmr config org show
cmr config org validate

cmr config repo init
cmr config repo show
cmr config repo validate
```

### Depois (Nova Estrutura)

```bash
cmr org config init
cmr org config show
cmr org config validate

cmr repo config init
cmr repo config show
cmr repo config validate
```

## :package: Implementação

### 1. app.py

- **Removido**: Import de `config_app`
- **Removido**: Registro de `config_app` como comando top-level

### 2. commands/org.py

- **Adicionado**: Imports de tipos de config (`OrgConfig`, `IssuesDefaults`, etc.)
- **Adicionado**: Subcommand group `config_app` dentro da classe `Org`
- **Implementado**:
  - `cmr org config init` - Inicializar config da organização
  - `cmr org config show` - Visualizar config (JSON ou table)
  - `cmr org config validate` - Validar config

### 3. commands/repo.py

- **Adicionado**: Imports de tipos de config (`RepoConfig`, `EffectiveConfig`)
- **Adicionado**: Subcommand group `config_app` dentro da classe `Repo`
- **Implementado**:
  - `cmr repo config init` - Inicializar config do repositório
  - `cmr repo config show` - Visualizar config (com opção `--effective`)
  - `cmr repo config validate` - Validar config (com check contra org)

## :sparkles: Funcionalidades

### Comandos Org Config

#### `cmr org config init`

```bash
cmr org config init \
  --name "Chimera Lab" \
  --github chimera-lab \
  --slogan "Building innovative tools"
```

- Cria `.chimera-lab/config/org.json`
- Inicializa com defaults completos
- Suporta `--force` para sobrescrever

#### `cmr org config show`

```bash
cmr org config show           # Rich table
cmr org config show --json    # JSON output
```

- Mostra identidade da organização
- Lista defaults configurados com ícones
- Timestamp de última atualização

#### `cmr org config validate`

```bash
cmr org config validate
```

- Valida JSON syntax
- Valida contra schema Pydantic
- Mostra informações básicas se válido

### Comandos Repo Config

#### `cmr repo config init`

```bash
cmr repo config init \
  --name "chimera-lab-cli.app" \
  --github chimera-lab/chimera-lab-cli.app \
  --description "CLI tool"
```

- Cria `.chimera-lab/config/repo.json`
- Detecta org config se disponível
- Mostra herança de defaults

#### `cmr repo config show`

```bash
cmr repo config show                # Repo config apenas
cmr repo config show --effective    # Merged com org
cmr repo config show --json         # JSON output
```

- Modo normal: config do repo
- Modo `--effective`: merged org + repo
- Suporta JSON e table output

#### `cmr repo config validate`

```bash
cmr repo config validate                # Com check org
cmr repo config validate --no-check-org # Standalone
```

- Valida JSON e schema
- Tenta merge com org config
- Indica se é standalone ou herda da org

## :file_folder: Estrutura de Arquivos

### Config da Organização

```
{org}/.chimera-lab/config/org.json
```

```json
{
  "version": 1,
  "org_name": "chimera-lab",
  "github_org": "chimera-lab",
  "slogan": "Building innovative tools",
  "updated_at": "2025-12-27T...",
  "defaults": {
    "issues": { ... },
    "milestones": { ... },
    "labels": { ... },
    "docs": { ... },
    "agents": { ... },
    "prompts": { ... },
    "knowledge": { ... },
    "repo_init": { ... }
  }
}
```

### Config do Repositório

```
{repo}/.chimera-lab/config/repo.json
```

```json
{
  "version": 1,
  "repo_name": "chimera-lab-cli.app",
  "github_repo": "chimera-lab/chimera-lab-cli.app",
  "description": "CLI tool",
  "updated_at": "2025-12-27T...",
  "overrides": {
    "docs": {
      "check_links": false
    }
  }
}
```

## :zap: Exemplos de Uso

### Setup Inicial de Organização

```bash
# 1. Init org config
cd /path/to/chimera-lab.org
cmr org config init \
  --name "Chimera Lab" \
  --github chimera-lab

# 2. Verificar
cmr org config show

# 3. Validar
cmr org config validate
```

### Setup de Novo Repositório

```bash
# 1. Criar repo e init git
mkdir my-repo
cd my-repo
git init

# 2. Init repo config
cmr repo config init \
  --name "my-repo" \
  --github chimera-lab/my-repo

# 3. Ver config efetiva (com org defaults)
cmr repo config show --effective

# 4. Validar
cmr repo config validate
```

### Visualização Avançada

```bash
# Ver org config como JSON
cmr org config show --json | jq '.defaults.docs'

# Ver repo config efetiva
cmr repo config show --effective

# Exportar para arquivo
cmr org config show --json > backup.json
```

## :electric_plug: Integração com Outros Comandos

### Walker Integration

- `cmr org config` usa `OrgService.get_org_path()` para encontrar org
- `cmr repo config` usa `require_repo_path()` para encontrar repo
- `cmr repo config show --effective` usa Walker para descobrir org

### Config Types

- Usa modelos Pydantic de `cmrlab.types.config`
- Validação automática em todos os loads
- Type safety completo

### Console Utils

- `print_error()`, `print_success()` para mensagens
- Rich tables para visualização
- Emoji shortcodes (`:check_mark:`, `:cross_mark:`)

## :construction: Arquivo Obsoleto

O arquivo `/src/cmrlab/commands/config.py` agora está **obsoleto** e pode ser removido após migração completa. Todos os comandos foram movidos para:

- `src/cmrlab/commands/org.py` (org config subcommands)
- `src/cmrlab/commands/repo.py` (repo config subcommands)

## :books: Próximos Passos

Com a base refatorada, agora é possível implementar funcionalidades avançadas:

1. **Set Commands** - Atualizar campos específicos

   - `cmr org config set --field "slogan" --value "New slogan"`
   - `cmr repo config set --field "overrides.docs.check_links" --value false`

1. **Export Commands** - Exportação YAML

   - `cmr org config export --format yaml`
   - `cmr repo config export --format yaml`

1. **Defaults Commands** - Aplicar defaults da org

   - `cmr repo config defaults apply`
   - `cmr repo config defaults apply --dry-run`

1. **Diff Commands** - Comparar configs

   - `cmr repo config diff`
   - `cmr repo config diff --format side-by-side`

1. **Sync Commands** - Sincronização em massa

   - `cmr org config sync defaults`
   - `cmr org config sync validate-all`
   - `cmr org config sync drift`

Ver [CONFIG_COMMAND_PLAN.md](./CONFIG_COMMAND_PLAN.md) para plano completo de expansão.

## :test_tube: Testing

### Comandos Testados

- :check_mark: `cmr org --help`
- :check_mark: `cmr org config --help`
- :check_mark: `cmr org config show`
- :check_mark: `cmr repo --help`
- :check_mark: `cmr repo config --help`

### Coverage

- [x] Org config init/show/validate
- [x] Repo config init/show/validate
- [x] Effective config merging
- [x] Error handling
- [x] Help text

## :link: Relacionado

- [CONFIG_COMMAND_PLAN.md](./CONFIG_COMMAND_PLAN.md) - Plano completo de expansão
- [../.github/copilot-instructions.md](../.github/copilot-instructions.md) - Guidelines do projeto
- [src/cmrlab/types/config.py](../src/cmrlab/types/config.py) - Modelos de configuração
- [src/cmrlab/services/config_service.py](../src/cmrlab/services/config_service.py) - Serviços de config

## :checkered_flag: Conclusão

Refatoração bem-sucedida que:

- :check_mark: Melhora hierarquia de comandos (`cmr org config` > `cmr config org`)
- :check_mark: Mantém todas as funcionalidades existentes
- :check_mark: Usa services e tipos já implementados
- :check_mark: Integra com Walker e console utils
- :check_mark: Segue convenções do projeto
- :check_mark: Prepara base para expansão futura
