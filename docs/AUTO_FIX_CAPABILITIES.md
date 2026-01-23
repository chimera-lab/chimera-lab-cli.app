# Auto-Fix Capabilities

## :book: Table of Contents

- [Auto-Fix Capabilities](#auto-fix-capabilities)
  - [:book: Table of Contents](#book-table-of-contents)
  - [:book: Table of content](#book-table-of-content)
  - [:clipboard: Overview](#clipboard-overview)
  - [:pushpin: 1. Version Tags](#pushpin-1-version-tags)
    - [O que faz](#o-que-faz)
    - [Formato](#formato)
    - [Características](#características)
    - [Exemplo de utilização](#exemplo-de-utilização)
  - [2. Emoji Headers - Mapa Completo](#2-emoji-headers---mapa-completo)
    - [📥 Instalação](#instalação)
    - [🚀 Uso & Deployment](#uso-deployment)
    - [:gear: Configuração](#gear-configuração)
    - [✨ Funcionalidades](#funcionalidades)
    - [👥 Comunidade](#comunidade)
    - [:book: Documentação](#book-documentação)
    - [:file\_folder: Estrutura](#file_folder-estrutura)
    - [✏️ Customização](#customização)
    - [🛠️ Desenvolvimento](#desenvolvimento)
    - [:test\_tube: Testes](#test_tube-testes)
    - [📜 Licença](#licença)
    - [👏 Créditos](#créditos)
    - [:clipboard: Resumo](#clipboard-resumo)
    - [:memo: Mudanças](#memo-mudanças)
    - [:building\_construction: Arquitetura](#building_construction-arquitetura)
    - [🔌 API](#api)
    - [🗄️ Base de Dados](#base-de-dados)
    - [🔐 Autenticação](#autenticação)
    - [🔒 Segurança](#segurança)
    - [:mag: Resolução de Problemas](#mag-resolução-de-problemas)
    - [:question: ❓ FAQ](#question-faq)
    - [:warning: Problemas](#warning-problemas)
    - [:bar\_chart: Status](#bar_chart-status)
    - [🗺️ Roadmap](#roadmap)
    - [:white\_check\_mark: :check\_mark: Todo](#white_check_mark-check_mark-todo)
    - [:tada: Release](#tada-release)
    - [:zap: :zap: Performance](#zap-zap-performance)
    - [📦 Dependências](#dependências)
    - [🎓 Tutoriais](#tutoriais)
    - [:bulb: Exemplos](#bulb-exemplos)
  - [:book: 3. Table of Contents](#book-3-table-of-contents)
    - [O que faz](#o-que-faz)
    - [Características](#características)
    - [Exemplo](#exemplo)
  - [4. Markdown Spacing](#4-markdown-spacing)
    - [O que faz](#o-que-faz)
    - [Regras aplicadas](#regras-aplicadas)
    - [Antes](#antes)
    - [Depois](#depois)
  - [5. Fluxo de Execução](#5-fluxo-de-execução)
  - [6. Exemplos Práticos](#6-exemplos-práticos)
    - [Exemplo 1: Repositório Novo](#exemplo-1-repositório-novo)
    - [Exemplo 2: Repositório Existente](#exemplo-2-repositório-existente)
    - [Exemplo 3: Com Submodules](#exemplo-3-com-submodules)
  - [7. Operações Não Destrutivas](#7-operações-não-destrutivas)
    - [Dry-Run Mode](#dry-run-mode)
    - [Aplicar Mudanças](#aplicar-mudanças)
  - [8. Integração com File Filter](#8-integração-com-file-filter)
  - [9. Estendibilidade](#9-estendibilidade)
    - [Adicionar novo emoji](#adicionar-novo-emoji)
    - [Criar nova função de fix](#criar-nova-função-de-fix)
  - [Resumo](#resumo)

## :book: Table of content

- [Table of content](#table-of-content)
- [Auto-Fix Capabilities](#auto-fix-capabilities)
  - [:clipboard: Overview](#clipboard-overview)
  - [:pushpin: 1. Version Tags](#pushpin-1-version-tags)
    - [O que faz](#o-que-faz)
    - [Formato](#formato)
    - [Características](#caractersticas)
    - [Exemplo de utilização](#exemplo-de-utilizao)
  - [2. Emoji Headers - Mapa Completo](#2-emoji-headers---mapa-completo)
    - [:inbox_tray: Instalação](#instalao)
    - [:rocket: Uso & Deployment](#uso-deployment)
    - [:gear: Configuração](#configurao)
    - [:sparkles: Funcionalidades](#funcionalidades)
    - [:busts_in_silhouette: Comunidade](#comunidade)
    - [:open_book: Documentação](#documentao)
    - [:file_folder: Estrutura](#estrutura)
    - [:pencil: Customização](#customizao)
    - [:hammer_and_wrench: Desenvolvimento](#desenvolvimento)
    - [:test_tube: Testes](#testes)
    - [:scroll: Licença](#licena)
    - [:clapping_hands: Créditos](#crditos)
    - [:clipboard: Resumo](#resumo)
    - [:memo: Mudanças](#mudanas)
    - [:building_construction: Arquitetura](#arquitetura)
    - [:electric_plug: API](#api)
    - [:file_cabinet: Base de Dados](#base-de-dados)
    - [:locked_with_key: Autenticação](#autenticao)
    - [:locked: Segurança](#segurana)
    - [:magnifying_glass_tilted_left: Resolução de Problemas](#resoluo-de-problemas)
    - [:question: :red_question_mark: FAQ](#question-faq)
    - [:warning: Problemas](#problemas)
    - [:bar_chart: Status](#status)
    - [:world_map: Roadmap](#roadmap)
    - [:white_check_mark: :check_mark_button: Todo](#whitecheckmark-todo)
    - [:party_popper: Release](#release)
    - [:zap: :high_voltage: Performance](#zap-performance)
    - [:package: Dependências](#dependncias)
    - [:graduation_cap: Tutoriais](#tutoriais)
    - [:light_bulb: Exemplos](#exemplos)
  - [:book: 3. Table of Contents](#book-3-table-of-contents)
    - [O que faz](#o-que-faz)
    - [Características](#caractersticas)
    - [Exemplo](#exemplo)
  - [4. Markdown Spacing](#4-markdown-spacing)
    - [O que faz](#o-que-faz)
    - [Regras aplicadas](#regras-aplicadas)
    - [Antes](#antes)
    - [Depois](#depois)
  - [5. Fluxo de Execução](#5-fluxo-de-execuo)
  - [6. Exemplos Práticos](#6-exemplos-prticos)
    - [Exemplo 1: Repositório Novo](#exemplo-1-repositrio-novo)
    - [Exemplo 2: Repositório Existente](#exemplo-2-repositrio-existente)
    - [Exemplo 3: Com Submodules](#exemplo-3-com-submodules)
  - [7. Operações Não Destrutivas](#7-operaes-no-destrutivas)
    - [Dry-Run Mode](#dry-run-mode)
    - [Aplicar Mudanças](#aplicar-mudanas)
  - [8. Integração com File Filter](#8-integrao-com-file-filter)
  - [9. Estendibilidade](#9-estendibilidade)
    - [Adicionar novo emoji](#adicionar-novo-emoji)
    - [Criar nova função de fix](#criar-nova-funo-de-fix)
  - [Resumo](#resumo)

## :clipboard: Overview

O comando `cmr docs fix` agora é capaz de corrigir automaticamente uma vasta gama de problemas em ficheiros de documentação Markdown, incluindo:

1. **Version Tags** - Adiciona `<!--(version=0.1.0)-->` automaticamente
1. **Emoji Headers** - Adiciona emojis pragmáticos para 50+ palavras-chave
1. **Table of Contents** - Gera e fixa TOC com ligações corretas
1. **Markdown Spacing** - Padroniza espaçamento entre secções
1. **Relative Links** - Corrige ligações relativas danificadas
1. **Missing README** - Gera README.md se não existir

______________________________________________________________________

## :pushpin: 1. Version Tags

### O que faz

Adiciona um tag de versão na localização correta do documento, após o cabeçalho H1.

### Formato

```markdown
## Main Title

<!--(version=0.1.0)-->

Rest of content...
```

### Características

- ✓ Insere apenas uma vez (detecta duplicatas)
- ✓ Localiza corretamente após H1
- ✓ Versão inicial padrão: `0.1.0`

### Exemplo de utilização

```bash
cmr docs fix --dry-run     # Preview sem aplicar
cmr docs fix               # Apply changes
```

______________________________________________________________________

## 2. Emoji Headers - Mapa Completo

Emojis são aplicados pragmaticamente baseados em palavras-chave nos títulos.

### 📥 Instalação

**Keywords**: `installation`, `install`

```markdown
## 📥 Installation

- Step 1
- Step 2
```

### 🚀 Uso & Deployment

**Keywords**: `usage`, `getting started`, `deployment`, `deploy`

```markdown
## 🚀 Usage

How to use...

## 🚢 Deployment
```

### :gear: Configuração

**Keywords**: `setup`, `configuration`, `configure`, `settings`

```markdown
## :gear: :gear: Setup
## :wrench: Configuration
```

### ✨ Funcionalidades

**Keywords**: `features`

```markdown
## :sparkles: ✨ Features
```

### 👥 Comunidade

**Keywords**: `contributing`, `contribution`, `contributors`

```markdown
## 👥 Contributing
```

### :book: Documentação

**Keywords**: `table of content`, `documentation`, `docs`, `references`, `resources`, `guide`, `tutorial`

```markdown
## :books: Documentation
## :books: References
```

### :file_folder: Estrutura

**Keywords**: `structure`, `directory`, `project structure`

```markdown
## :file_folder: Repository Structure
```

### ✏️ Customização

**Keywords**: `customization`, `customize`

```markdown
## ✏️ Customizing for Your Repository
```

### 🛠️ Desenvolvimento

**Keywords**: `development`, `dev`

```markdown
## 🛠️ Development
```

### :test_tube: Testes

**Keywords**: `testing`, `tests`

```markdown
## :test_tube: Testing
```

### 📜 Licença

**Keywords**: `license`

```markdown
## 📜 License
```

### 👏 Créditos

**Keywords**: `credits`, `acknowledgments`

```markdown
## 👏 Credits
```

### :clipboard: Resumo

**Keywords**: `overview`, `about`, `prerequisites`, `requirements`

```markdown
## :clipboard: Overview
## :information_source: ℹ️ About
```

### :memo: Mudanças

**Keywords**: `changelog`, `version`

```markdown
## :memo: Changelog
## 📌 Version
```

### :building_construction: Arquitetura

**Keywords**: `architecture`

```markdown
## :building_construction: Architecture
```

### 🔌 API

**Keywords**: `api`, `endpoints`

```markdown
## 🔌 API Reference
```

### 🗄️ Base de Dados

**Keywords**: `database`, `db`

```markdown
## 🗄️ Database Schema
```

### 🔐 Autenticação

**Keywords**: `authentication`, `auth`

```markdown
## 🔐 Authentication
```

### 🔒 Segurança

**Keywords**: `security`

```markdown
## 🔒 Security
```

### :mag: Resolução de Problemas

**Keywords**: `troubleshooting`

```markdown
## :mag: Troubleshooting
```

### :question: ❓ FAQ

**Keywords**: `faq`, `frequently asked`, `how to`

```markdown
## :question: ❓ FAQ
```

### :warning: Problemas

**Keywords**: `issues`

```markdown
## :warning: :warning: Known Issues
```

### :bar_chart: Status

**Keywords**: `status`

```markdown
## :bar_chart: Project Status
```

### 🗺️ Roadmap

**Keywords**: `roadmap`

```markdown
## 🗺️ Roadmap
```

### :white_check_mark: :check_mark: Todo

**Keywords**: `todo`

```markdown
## :white_check_mark: :check_mark: Todo
```

### :tada: Release

**Keywords**: `release`

```markdown
## :tada: Release Notes
```

### :zap: :zap: Performance

**Keywords**: `performance`

```markdown
## :zap: :zap: Performance
```

### 📦 Dependências

**Keywords**: `dependencies`, `packages`

```markdown
## 📦 Dependencies
```

### 🎓 Tutoriais

**Keywords**: `tutorial`

```markdown
## 🎓 Tutorial
```

### :bulb: Exemplos

**Keywords**: `examples`

```markdown
## :bulb: Examples
```

______________________________________________________________________

## :book: 3. Table of Contents

### O que faz

Gera automaticamente uma TOC baseada nos headers do documento.

### Características

- ✓ Insere após o primeiro header H1
- ✓ Gera ligações internas corretas
- ✓ Suporta headers aninhados até H6
- ✓ Inclui emojis nas ligações

### Exemplo

```markdown
## :clipboard: My Project

## :book: Table of content

- [:book: Installation](#installation)
- [🚀 Usage](#usage)
  - [Quick Start](#quick-start)
  - [Advanced](#advanced)

## :book: Installation
...
```

______________________________________________________________________

## 4. Markdown Spacing

### O que faz

Padroniza espaçamento entre secções para melhor legibilidade.

### Regras aplicadas

- ✓ Duas linhas em branco antes de headers H2
- ✓ Uma linha em branco antes de headers H3+
- ✓ Remove múltiplas linhas em branco consecutivas

### Antes

```markdown
## Title


## Section 1
content


### Subsection
```

### Depois

```markdown
## Title

## Section 1

content

### Subsection
```

______________________________________________________________________

## 5. Fluxo de Execução

O comando `fix()` executa os passos nesta ordem:

```
1. Verifica se README.md existe
   ↓ Se não, gera novo README.md
   
2. Verifica ligações relativas
   ↓ Corrige se danificadas
   
3. Adiciona versão tag ao README
   ↓ Se não existir, insere <!--(version=0.1.0)-->
   
4. Adiciona emoji headers a TODOS os .md
   ↓ Para cada keyword encontrada
   
5. Corrige .github/README.md especialmente
   ↓ Se ficheiro existir
   
6. Corrige TOC e espaçamento
   ↓ Em TODOS os ficheiros markdown
```

______________________________________________________________________

## 6. Exemplos Práticos

### Exemplo 1: Repositório Novo

```bash
cd /novo/repositorio
cmr docs fix --dry-run
## Would generate README.md
## :pushpin: Would add version tag to README.md
## Would add emoji headers in README.md

cmr docs fix
## ✓ Generated README.md
## :pushpin: ✓ Added version tag to README.md
## ✓ Added emoji headers in README.md
```

### Exemplo 2: Repositório Existente

```bash
cd /repositorio/existente
cmr docs fix --dry-run
## :busts_in_silhouette: Would add emoji headers in CONTRIBUTING.md
## Would update markdown spacing/TOC in README.md
## :books: Would add emoji headers in docs/API.md

cmr docs fix
## :busts_in_silhouette: ✓ Added emoji headers in CONTRIBUTING.md
## ✓ Updated markdown spacing/TOC in README.md
## :books: ✓ Added emoji headers in docs/API.md
```

### Exemplo 3: Com Submodules

```bash
cd /repositorio/com-submodules
cmr docs fix
## ✓ Added emoji headers in README.md
## ✓ Updated markdown spacing/TOC in README.md
## (Ignora ficheiros em .github/.template/ e test.repository/)
```

______________________________________________________________________

## 7. Operações Não Destrutivas

### Dry-Run Mode

```bash
cmr docs fix --dry-run
```

- ✓ Mostra o que seria corrigido
- ✓ NÃO modifica nenhuns ficheiros
- ✓ Perfeito para preview antes de aplicar

### Aplicar Mudanças

```bash
cmr docs fix
```

- ✓ Aplica todas as correções
- ✓ Mostra cada correção com ✓
- ✓ Preserva o conteúdo original (apenas formata)

______________________________________________________________________

## 8. Integração com File Filter

O comando `cmr docs fix` respeita automaticamente:

- ✓ **Repository Boundary** - Apenas ficheiros dentro do repo
- ✓ **.gitignore Rules** - Respeita git check-ignore
- ✓ **Git Submodules** - Exclui submodules (.github/.template/, test.repository/)
- ✓ **Exclude Patterns** - Ignora .git, .venv, etc.

Isto significa que mesmo num repositório complexo com múltiplos submodules, apenas os ficheiros da base principal são processados.

______________________________________________________________________

## 9. Estendibilidade

Para adicionar novos auto-fixes:

### Adicionar novo emoji

```python
emoji_map = {
    # ... existing mappings ...
    "my-keyword": ":dart:",  # Add new mapping
}
```

### Criar nova função de fix

```python
@staticmethod
def _fix_my_feature(content: str) -> str:
    """Fix my feature in markdown."""
    # Implementation
    return fixed_content

## Depois no fix() function:
for md_file in get_markdown_files(repo_path):
    content = self._read_file(md_file)
    fixed_content = self._fix_my_feature(content)
    if fixed_content != content:
        if not dry_run:
            md_file.write_text(fixed_content, encoding="utf-8")
        console.print(f"[bold green]✓[/bold green] Fixed feature in {md_file.relative_to(repo_path)}")
```

______________________________________________________________________

## Resumo

| Feature | Status | Keywords | Automático | |---------|--------|----------|-----------| | Version Tags | :check_mark: Ativo | N/A | Sempre | | Emoji Headers | :check_mark: Ativo | 50+ keywords | Por keyword | | Table of Contents | :check_mark: Ativo | H1-H6 headers | Sempre | | Markdown Spacing | :check_mark: Ativo | Headers | Sempre | | Relative Links | :check_mark: Ativo | Links | Se danificadas | | Missing README | :check_mark: Ativo | N/A | Se não existir |

**Resultado Final**: Documentação profissional, consistente e bem-formatada! :books:✨
