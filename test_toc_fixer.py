#!/usr/bin/env python
"""Test TOCFixer directly without full package imports."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Import only what we need without triggering full package import
from cmrlab.utils.fixers import toc

# Mock config
class MockConfig:
    class ValidationRules:
        class TOC:
            enabled = True
            auto_generate = True
        toc = TOC()
    validation_rules = ValidationRules()

# Test content
content = """# :file: Bug Report

## :book: Table of Contents

- [:file: Bug Report](#file-bug-report)
  - [:book: Table of Contents](#book-table-of-contents)
  - [assignees: '']( #assignees-)

---
name: Bug report
assignees: ''
---

## :loudspeaker: Introduction

Test content."""

print("🧪 Testing TOCFixer...")
print("="*60)

fixer = toc.TOCFixer(Path('.'), MockConfig())
fixed, count = fixer.fix(content)

# Verificações
toc_self_ref = '[:book: Table of Contents](#book-table-of-contents)' in fixed
yaml_preserved = 'name: Bug report' in fixed
assignees_line = "[assignees:" in fixed

print(f"✅ TOC auto-referência presente: {toc_self_ref}")
print(f"✅ YAML frontmatter preservado: {yaml_preserved}")
print(f"✅ Link inválido removido: {not assignees_line}")
print(f"✅ Mudanças aplicadas: {count}")
print("\n--- Fixed TOC Section ---")
lines = fixed.split('\n')
for i, line in enumerate(lines[:15], 1):
    print(f"{i:2}: {line}")

print("\n--- YAML Section ---")
for i, line in enumerate(lines[12:20], 13):
    print(f"{i:2}: {line}")
