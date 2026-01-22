# Design da Configuração de Padrões no settings.json

## :book: Table of Contents

- [Design da Configuração de Padrões no settings.json](#design-da-configuração-de-padrões-no-settingsjson)
  - [Estrutura Proposta](#estrutura-proposta)
  - [Contextos e Uso](#contextos-e-uso)
    - [1. Template Documents (\\_collect\_template\_docs)](#1-template-documents-_collect_template_docs)
    - [2. Agents List](#2-agents-list)
    - [3. Prompts List](#3-prompts-list)
    - [4. Knowledge List](#4-knowledge-list)
    - [5. Docs Commands](#5-docs-commands)
  - [Fallbacks](#fallbacks)
  - [Exemplo de Customização](#exemplo-de-customização)

## Estrutura Proposta

```json
{
  "skip_files": [],
  "custom_variables": {},
  "patterns": {
    "doc_patterns": [
      "*.md",
      "docs/*.md", 
      "CHANGELOG.md",
      "README.md",
      "LICENSE",
      "CODE_OF_CONDUCT.md",
      "CONTRIBUTING.md",
      "SECURITY.md"
    ],
    "github_patterns": [
      ".github/*.md",
      ".github/**/*.md"
    ],
    "agent_patterns": [
      "*.md"
    ],
    "prompt_patterns": [
      "*.md"
    ],
    "knowledge_patterns": [
      "*.md"
    ],
    "docs_default_pattern": "**/*.md"
  }
}
```

## Contextos e Uso

### 1. Template Documents (\_collect_template_docs)

- **Padrões**: `doc_patterns` + `github_patterns` (se include_github=True)
- **Arquivos**: repo.py, template.py
- **Funções**: \_collect_template_docs()

### 2. Agents List

- **Padrões**: `agent_patterns`
- **Arquivos**: agents.py
- **Funções**: load_agents_from_directory()

### 3. Prompts List

- **Padrões**: `prompt_patterns`
- **Arquivos**: prompts.py
- **Funções**: load_prompts_from_directory()

### 4. Knowledge List

- **Padrões**: `knowledge_patterns`
- **Arquivos**: knowledge_service.py
- **Funções**: list_knowledge_documents(), update_knowledge_documents(), validate_knowledge()

### 5. Docs Commands

- **Padrões**: `docs_default_pattern`
- **Arquivos**: docs.py
- **Funções**: fix(), format commands (pattern option default)

## Fallbacks

1. **Carregamento**: Tentar carregar do `settings.json`
1. **Fallback**: Usar valores default hardcoded se key não existir
1. **Validação**: Garantir que patterns são listas válidas

## Exemplo de Customização

```json
{
  "patterns": {
    "doc_patterns": [
      "*.md",
      "*.txt", 
      "documentation/*.md",
      "guides/*.md"
    ],
    "agent_patterns": [
      "*.md",
      "*.agent"
    ],
    "docs_default_pattern": "documentation/**/*.md"
  }
}
```

Isso permite:

- Adicionar novos tipos de arquivo (\*.txt, \*.agent)
- Mudar diretórios padrão (documentation/ ao invés de docs/)
- Customizar comportamento específico por contexto
