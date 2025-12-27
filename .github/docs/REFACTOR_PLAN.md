# 🏗️ Plano de Refatoração: Sistema de Validação Template-Aware

## 📋 Resumo Executivo

Este documento detalha o plano completo para refatorar o módulo `cmr docs` e implementar um sistema de validação consciente de templates, onde cada template (repository, topic, app, etc.) define suas próprias regras de validação.

**Duração Estimada**: 3-4 dias  
**Complexidade**: Média-Alta  
**Impacto**: Alto (melhoria significativa na arquitetura e usabilidade)

---

## 🎯 Objetivos

1. **Eliminar validações universais rígidas** que não se aplicam a todos os templates
2. **Criar sistema de configuração por template** com regras específicas
3. **Modularizar validadores** em classes independentes e testáveis
4. **Reduzir duplicação de código** (1384 linhas → ~600 linhas distribuídas)
5. **Melhorar mensagens de erro** com contexto do template
6. **Facilitar extensão** para novos templates e regras

---

## 📦 Estrutura Final Proposta

```
src/cmrlab/
├── commands/
│   └── docs.py                     # Comandos check/fix (simplificado)
├── core/
│   ├── walker.py                   # ✅ Já movido
│   ├── file_filter.py              # ✅ Já movido
│   └── template_config.py          # 🆕 Carrega validation rules
├── validators/
│   ├── __init__.py
│   ├── base.py                     # 🆕 ABC BaseValidator
│   ├── docs_validator.py           # 🆕 Orquestrador de validações
│   ├── metadata.py                 # ✅ Já movido
│   ├── links.py                    # 🆕 Unifica LinkChecker + _check_links
│   ├── headers.py                  # 🆕 Validação de headers/emojis
│   ├── toc.py                      # 🆕 Table of Contents
│   ├── markdown.py                 # 🆕 Spacing (MD032, etc)
│   └── template_files.py           # 🆕 Compliance com template
├── utils/
│   ├── console.py                  # ✅ Já movido
│   ├── tree.py                     # ✅ Já movido
│   ├── rules.py                    # ✅ Já movido
│   └── fixers/
│       ├── __init__.py             # 🆕
│       ├── base.py                 # 🆕 ABC BaseFixer
│       ├── headers.py              # 🆕 Auto-fix emojis
│       ├── toc.py                  # 🆕 Auto-gera TOC
│       └── markdown.py             # 🆕 Auto-fix spacing
└── types/
    ├── validation.py               # ✅ Já existe
    └── template_rules.py           # 🆕 Pydantic models para rules
```

---

## 🔄 Fases de Implementação

### **Fase 1: Infraestrutura de Templates** (4-6 horas)

#### 1.1 Criar TemplateConfig em `core/`

**Arquivo**: `src/cmrlab/core/template_config.py`

```python
"""Template configuration and validation rules loader."""

from pathlib import Path
from typing import Optional
import json

from cmrlab.types.template_rules import ValidationRules
from cmrlab.commands.template import TemplateSystem


class TemplateConfig:
    """Loads and manages template-specific validation rules."""
    
    def __init__(self, repo_path: Path):
        self.repo_path = repo_path
        self.template_name = self._detect_template()
        self.validation_rules = self._load_validation_rules()
    
    def _detect_template(self) -> str:
        """Detect which template this repository uses."""
        meta_path = self.repo_path / ".chimera-lab" / "meta.json"
        if meta_path.exists():
            meta = json.loads(meta_path.read_text())
            return meta.get("template", "repository.template")
        return "repository.template"
    
    def _load_validation_rules(self) -> ValidationRules:
        """Load validation rules from template manifest."""
        template_system = TemplateSystem()
        template_root, manifest_path = template_system.discover(self.repo_path)
        
        if manifest_path:
            manifest = template_system.resolve_manifest(manifest_path)
            # Carregar regras do manifest
            rules_data = manifest.extra.get("validation", {})
            return ValidationRules.model_validate(rules_data)
        
        # Default rules se não encontrar template
        return ValidationRules.default()
```

**Saída**: Classe funcional que carrega template e suas regras

---

#### 1.2 Definir ValidationRules Model

**Arquivo**: `src/cmrlab/types/template_rules.py`

```python
"""Pydantic models for template validation rules."""

from typing import List, Optional
from pydantic import BaseModel, Field


class HeaderRules(BaseModel):
    """Rules for header validation."""
    require_emoji: bool = True
    approved_emojis: List[str] = Field(default_factory=list)
    # Se vazio, permite qualquer emoji
    
    class Config:
        extra = "ignore"


class LinkRules(BaseModel):
    """Rules for link validation."""
    require_emoji_prefix: bool = True
    check_external: bool = False
    allowed_prefixes: dict = Field(default_factory=dict)
    # {"external": ":globe_with_meridians:", ...}
    
    class Config:
        extra = "ignore"


class TOCRules(BaseModel):
    """Rules for Table of Contents."""
    required: bool = True
    max_depth: int = 6
    position: str = "after_h1"  # "after_h1", "before_h2", "custom"
    
    class Config:
        extra = "ignore"


class MarkdownRules(BaseModel):
    """Rules for markdown formatting."""
    enforce_spacing: bool = True
    blank_lines_around_headers: bool = True
    blank_lines_around_lists: bool = True
    
    class Config:
        extra = "ignore"


class ValidationRules(BaseModel):
    """Complete set of validation rules for a template."""
    headers: HeaderRules = Field(default_factory=HeaderRules)
    links: LinkRules = Field(default_factory=LinkRules)
    toc: TOCRules = Field(default_factory=TOCRules)
    markdown: MarkdownRules = Field(default_factory=MarkdownRules)
    
    @classmethod
    def default(cls) -> "ValidationRules":
        """Default validation rules (repository.template base)."""
        return cls(
            headers=HeaderRules(require_emoji=True, approved_emojis=[]),
            links=LinkRules(require_emoji_prefix=True),
            toc=TOCRules(required=True),
            markdown=MarkdownRules(enforce_spacing=True)
        )
    
    class Config:
        extra = "ignore"
```

**Saída**: Types completos para todas as regras de validação

---

#### 1.3 Integrar com TemplateSystem

**Modificar**: `src/cmrlab/commands/template.py`

Adicionar método para carregar validation rules:

```python
def load_validation_rules(self, manifest: TemplateManifest) -> dict:
    """Extract validation rules from manifest."""
    # Manifests podem ter seção "validation" com regras
    return manifest.extra.get("validation", {})
```

**Saída**: TemplateSystem consegue fornecer validation rules

---

### **Fase 2: Refatorar Validadores** (8-10 horas)

#### 2.1 Extrair LinkChecker para `validators/`

**Arquivo**: `src/cmrlab/validators/links.py`

- Mover `LinkChecker` de `commands/docs.py`
- Unificar com lógica de `_check_links`
- Adicionar template awareness:

```python
class LinkValidator(BaseValidator):
    def __init__(self, repo_path: Path, config: TemplateConfig):
        self.repo_path = repo_path
        self.config = config
        self.rules = config.validation_rules.links
    
    def validate(self) -> List[ValidationIssue]:
        if not self.rules.require_emoji_prefix:
            return []  # Skip if template doesn't require
        
        # Validação de links com emoji conforme regras
        ...
```

**Saída**: Validador unificado template-aware

---

#### 2.2 Criar HeaderValidator

**Arquivo**: `src/cmrlab/validators/headers.py`

```python
class HeaderValidator(BaseValidator):
    def validate(self) -> List[ValidationIssue]:
        if not self.config.validation_rules.headers.require_emoji:
            return []
        
        # Validar emojis conforme lista approved_emojis
        ...
```

**Saída**: Validação de headers separada e configurável

---

#### 2.3 Criar TOCValidator

**Arquivo**: `src/cmrlab/validators/toc.py`

```python
class TOCValidator(BaseValidator):
    def validate(self) -> List[ValidationIssue]:
        if not self.config.validation_rules.toc.required:
            return []
        
        # Validar presença e posição de TOC
        ...
```

**Saída**: Validação de TOC condicional

---

#### 2.4 Criar MarkdownValidator

**Arquivo**: `src/cmrlab/validators/markdown.py`

```python
class MarkdownValidator(BaseValidator):
    def validate(self) -> List[ValidationIssue]:
        if not self.config.validation_rules.markdown.enforce_spacing:
            return []
        
        # MD032 e outras regras de spacing
        ...
```

**Saída**: Validação de markdown formatação

---

#### 2.5 Criar TemplateFileValidator

**Arquivo**: `src/cmrlab/validators/template_files.py`

Move lógica de `_check_template_files` e `_check_submodules_section`.

**Saída**: Validação de compliance com template

---

### **Fase 3: Criar Base Validator** (2-3 horas)

#### 3.1 Implementar BaseValidator

**Arquivo**: `src/cmrlab/validators/base.py`

```python
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List

from cmrlab.core.template_config import TemplateConfig
from cmrlab.types.validation import ValidationIssue


class BaseValidator(ABC):
    """Abstract base class for all validators."""
    
    def __init__(self, repo_path: Path, config: TemplateConfig):
        self.repo_path = repo_path
        self.config = config
    
    @abstractmethod
    def validate(self) -> List[ValidationIssue]:
        """Run validation and return list of issues."""
        pass
    
    def is_enabled(self) -> bool:
        """Check if this validator should run for current template."""
        return True
```

**Saída**: Interface padronizada para todos os validadores

---

#### 3.2 Adaptar Validadores

Fazer todos os validadores criados herdarem de `BaseValidator`.

**Saída**: Validadores com interface consistente

---

### **Fase 4: Refatorar DocsCommand** (4-5 horas)

#### 4.1 Criar DocsValidator Orquestrador

**Arquivo**: `src/cmrlab/validators/docs_validator.py`

```python
class DocsValidator:
    """Orchestrates all documentation validators."""
    
    def __init__(self, repo_path: Path):
        self.repo_path = repo_path
        self.config = TemplateConfig(repo_path)
        
        # Registrar todos os validadores
        self.validators = [
            MetadataValidator(repo_path, self.config),
            LinkValidator(repo_path, self.config),
            HeaderValidator(repo_path, self.config),
            TOCValidator(repo_path, self.config),
            MarkdownValidator(repo_path, self.config),
            TemplateFileValidator(repo_path, self.config),
        ]
    
    def validate_all(self) -> List[ValidationIssue]:
        """Run all validators."""
        issues = []
        for validator in self.validators:
            if validator.is_enabled():
                issues.extend(validator.validate())
        return issues
```

**Saída**: Orquestrador centralizado

---

#### 4.2 Simplificar Comando Check

**Modificar**: `src/cmrlab/commands/docs.py`

```python
@self.command()
def check(path: str = ".", strict: bool = False):
    """Check documentation quality."""
    repo_path = Path(path).resolve()
    
    # Usa o orquestrador
    validator = DocsValidator(repo_path)
    issues = validator.validate_all()
    
    # Imprime relatório
    result = _summarize(issues)
    _print_report(result, repo_path)
    
    if result.total_errors > 0:
        raise typer.Exit(1)
```

**Saída**: Comando check simplificado de 300+ linhas para ~20 linhas

---

#### 4.3 Remover Código Duplicado

Remover de `commands/docs.py`:
- ❌ `_check_links` (duplicado, usar LinkValidator)
- ❌ `_check_docstrings` (nunca usado)
- ❌ `_check_metadata` (usar MetadataValidator)
- ❌ 7 métodos estáticos duplicados
- ❌ Classe `LinkChecker` (movida)

**Saída**: docs.py reduzido de 1384 para ~400 linhas

---

### **Fase 5: Implementar Fixers** (6-8 horas)

#### 5.1 Criar BaseFixer

**Arquivo**: `src/cmrlab/utils/fixers/base.py`

```python
class BaseFixer(ABC):
    @abstractmethod
    def fix(self, content: str) -> str:
        """Apply fixes to content."""
        pass
```

---

#### 5.2-5.4 Implementar Fixers Específicos

Criar fixers para headers, TOC, e markdown spacing.

---

#### 5.5 Refatorar Comando Fix

Simplificar usando os novos fixers template-aware.

---

### **Fase 6: Templates com Validation Rules** (3-4 horas)

#### 6.1 Definir Schema

**Arquivo**: `.github/docs/TEMPLATE_VALIDATION_SCHEMA.md`

Documentar estrutura completa de validation rules.

---

#### 6.2-6.3 Adicionar Rules aos Templates

Adicionar seção `validation` nos manifests:

**repository.template manifest.json**:
```json
{
  "validation": {
    "headers": {
      "require_emoji": true,
      "approved_emojis": [":book:", ":wrench:", ...]
    },
    "links": {
      "require_emoji_prefix": true
    },
    "toc": {
      "required": true
    }
  }
}
```

**app.template manifest.json**:
```json
{
  "extends": "repository.template",
  "validation": {
    "headers": {
      "require_emoji": false
    },
    "toc": {
      "required": false
    }
  }
}
```

---

### **Fase 7: Testes e Validação** (4-5 horas)

#### 7.1 Testar com test.repository

```bash
cd test.repository
cmr docs check .
```

Validar que:
- ✅ Detecta template correto
- ✅ Aplica regras específicas
- ✅ Mensagens de erro mencionam template

---

#### 7.2 Testar Fix Command

```bash
cmr docs fix --dry-run .
```

Validar correções propostas.

---

#### 7.3 Testar Múltiplos Templates

Testar com repos usando diferentes templates.

---

#### 7.4 Backward Compatibility

Garantir que repos sem `.chimera-lab/meta.json` usam defaults.

---

### **Fase 8: Documentação e Cleanup** (3-4 horas)

#### 8.1-8.3 Atualizar Documentação

- `CLI_GUIDELINES.md`: Nova arquitetura
- `ARCHITECTURE.md`: Fluxo template-aware
- `VALIDATOR_MIGRATION.md`: Guia de migração

---

#### 8.4 Remover app.py Legado

Se `app.py` não é mais necessário (temos `cli.py`):

```bash
rm src/cmrlab/app.py
```

---

#### 8.5 Verificar Entry Points

**Verificar** `pyproject.toml`:

```toml
[project.scripts]
cmr = "cmrlab.main:main"  # ✅ Correto
```

**Testar**:
```bash
pip install -e .
cmr --help
```

---

## 🎯 Critérios de Sucesso

- [ ] Todos os testes manuais passam
- [ ] `cmr docs check test.repository` detecta template correto
- [ ] Validações condicionais funcionam (headers emoji opcional em app.template)
- [ ] Fix command funciona com dry-run
- [ ] Código reduzido de 1384 para ~600 linhas distribuídas
- [ ] Zero código duplicado
- [ ] Documentação atualizada
- [ ] Entry points funcionam

---

## 📊 Métricas de Impacto

| Métrica | Antes | Depois | Melhoria |
|---------|-------|--------|----------|
| Linhas em docs.py | 1384 | ~400 | -71% |
| Validadores modulares | 0 | 6 | +100% |
| Código duplicado | 7 métodos | 0 | -100% |
| Templates com rules | 0 | 3+ | +100% |
| Flexibilidade | Baixa | Alta | +++++ |

---

## 🚀 Como Executar

### Opção 1: Sequencial (Recomendado)

```bash
# Começar pela Fase 1
# TODO 1-4: Infraestrutura
git checkout -b feature/template-aware-validation

# Implementar TemplateConfig
# ... (seguir o plano)

# Testar após cada fase
cmr docs check test.repository
```

### Opção 2: Paralelo (Experiente)

- Fase 1-3: Infraestrutura + Base classes
- Fase 2: Validadores (paralelizável)
- Fase 4-5: Integração

---

## ⚠️ Riscos e Mitigações

| Risco | Probabilidade | Impacto | Mitigação |
|-------|---------------|---------|-----------|
| Breaking changes em repos existentes | Média | Alto | Backward compatibility + migration guide |
| Templates sem validation section | Alta | Baixo | Defaults funcionais |
| Performance com muitos validadores | Baixa | Médio | Lazy loading + caching |
| Complexidade dos manifests | Média | Médio | Schema bem documentado |

---

## 📝 Próximos Passos Imediatos

1. **Revisar este plano** com o time
2. **Criar branch** `feature/template-aware-validation`
3. **Começar Fase 1.1**: Criar `TemplateConfig`
4. **Testar incrementalmente** após cada fase

---

**Status**: 🟡 Planejamento Completo - Aguardando Aprovação  
**Atualizado**: 2025-12-26  
**Responsável**: CLI Developer AI
