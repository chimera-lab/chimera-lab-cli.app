# Validation System Research Plan

## :telescope: Investigation Objectives

### 1. Fix Command False Positives

**Problem**: `cmr docs fix` reports fixing errors that don't exist

**Root Cause Identified**:
- Location: `src/cmrlab/utils/fixers/orchestrator.py` lines 130-250
- Each fixer returns `fixed_count` based on pattern matches, not actual content changes
- Orchestrator sums all `fixed_count` values even when `fixed_content == original_content`
- Example: LinkFixer counts 5 pattern matches → reports "5 fixes" even if content unchanged

**Current Logic**:
```python
# Line 137: Each fixer returns (fixed_content, fix_count)
fixed_content, results = self.fix_content(original_content)

# Line 214: Count is sum of all fixer reports
total_fixes = sum(r.fixed_count for r in results)

# Line 217: Only writes if content different, but ALWAYS reports total_fixes
if total_fixes > 0 and not dry_run and fixed_content != original_content:
    file_path.write_text(fixed_content, encoding="utf-8")

# BUG: Reports total_fixes even when content didn't change!
return FixerSummary(file_path=file_path, total_fixes=total_fixes, results=results)
```

**Required Fix**:
- Option A: Each fixer compares before/after content, only counts if different
- Option B: Orchestrator recalculates total_fixes based on actual content change
- Option C: Orchestrator sets total_fixes=0 when `fixed_content == original_content`

**Files to Investigate**:
- [ ] `src/cmrlab/utils/fixers/base.py` - BaseFixer interface
- [ ] `src/cmrlab/utils/fixers/links.py` - Example fixer implementation
- [ ] `src/cmrlab/utils/fixers/headers.py` - Example fixer implementation
- [ ] All fixers in `src/cmrlab/utils/fixers/*.py` - Fix counting logic

**Test Case**:
```bash
# Create file with already-correct content
echo "# :file_folder: Test\n\n [link](test.md)" > test.md

# Run fix command
cmr docs fix test.md

# EXPECTED: "0 fixes applied"
# ACTUAL: "2 fixes applied" (header emoji + link emoji, but patterns already matched)
```

---

### 2. PyMarkdown Rule Display Completeness

**Problem**: Verify all enabled PyMarkdown rules are shown to users

**Current State**:
- 50+ PyMarkdown rules available (MD001-MD048, PML100-PML101)
- MarkdownLintValidator uses `PyMarkdownApi().scan_path()`
- Issues converted to ValidationIssue with severity mapping
- DocsValidator filters by file path (recently fixed path matching bug)

**Questions to Answer**:
- [ ] Are all PyMarkdownApi scan results being converted to ValidationIssue?
- [ ] Is severity mapping correct (ERROR vs WARNING vs INFO)?
- [ ] Are any rules silently failing/skipped?
- [ ] Do disabled rules get reported anywhere (for user awareness)?

**Files to Investigate**:
- [ ] `src/cmrlab/validators/markdown_lint.py` lines 70-115 (validate method)
- [ ] Check if `scan_path()` returns all issues or truncates
- [ ] Verify severity mapping: MD051/MD052 → ERROR, others → WARNING
- [ ] Check if pragma_errors and critical_errors are handled

**Test Case**:
```bash
# Enable ALL rules (remove from disabled list)
# Create file violating multiple rules
cat > test.md <<EOF
# Test
Missing blank line here
- list item
## Skipped H2 (MD001)
line that is very long exceeding the maximum configured line length limit (MD013)
EOF

# Run validation
cmr docs validate test.md

# Verify ALL violations shown:
# - MD012 (no-multiple-blanks)
# - MD001 (heading-increment)
# - MD013 (line-length)
# - MD032 (blanks-around-lists)
```

**Configuration Check**:
```python
# Verify disabled_rules are actually disabled
from cmrlab.core.template_config import TemplateConfig
config = TemplateConfig(Path.cwd())
print(f"Disabled: {config.validation_rules.markdown.disabled_rules}")
print(f"MD013 enabled: {'MD013' not in config.validation_rules.markdown.disabled_rules}")
```

---

### 3. PyMarkdown Table Validation

**Problem**: Understand PyMarkdown's table validation capabilities

**Current Understanding**:
- MD013 (line-length) indirectly detects malformed tables (lines too long)
- No specific "table structure" rule visible in `pymarkdown plugins list`
- Malformed tables manifest as single 400+ character lines

**Research Tasks**:
- [ ] Check PyMarkdown GitHub issues for table validation features
- [ ] Review pymarkdownlnt source code for table-specific rules
- [ ] Test if any rules validate table structure (column alignment, pipe syntax)
- [ ] Check if MD013 is the ONLY way to detect table issues

**Test Cases**:
```markdown
<!-- Test 1: Malformed table (missing pipes) -->
| Header 1 | Header 2 |
| Cell 1 Cell 2 |

<!-- Test 2: Misaligned columns -->
| Header 1 | Header 2 |
|---|---|---|
| Cell 1 | Cell 2 | Cell 3 |

<!-- Test 3: Single-line table (broken) -->
| Header 1 | Header 2 | |---|---| | Cell 1 | Cell 2 |

<!-- Test 4: Valid table -->
| Header 1 | Header 2 |
|---|---|
| Cell 1 | Cell 2 |
```

**Expected Behavior**:
- MD013 should catch Test 3 (single line >200 chars)
- Question: Does PyMarkdown validate Tests 1 and 2?

**Alternative Solutions if No Table Rules**:
1. Keep MD013 line-length detection (current approach)
2. Add custom TableValidator checking:
   - Pipe alignment
   - Header separator row format
   - Column count consistency
   - Cell content escaping

**PyMarkdown Documentation**:
- [ ] Check https://github.com/jackdewinter/pymarkdown docs
- [ ] Search for "table" in plugin documentation
- [ ] Check CommonMark spec for table requirements (not in core spec, GFM extension)

---

### 4. PyMarkdown Frontmatter Validation

**Problem**: Can PyMarkdown validate frontmatter? Can we delete our custom validator?

**Current Implementation**:
- Custom frontmatter validator in `src/cmrlab/validators/frontmatter.py`
- Checks YAML syntax, required fields, skill/prompt format
- Example: Validates `.prompt` fenced blocks with `agent`, `model` fields

**Research Tasks**:
- [ ] Check if PyMarkdown has frontmatter rule (MD-xxx or PMLxxx)
- [ ] Review pymarkdownlnt source for YAML frontmatter parsing
- [ ] Test if PyMarkdown handles `---` YAML frontmatter blocks
- [ ] Test if PyMarkdown validates custom fenced blocks (`.prompt`, `.skill`)

**Test Cases**:
```markdown
---
title: Test
author: Developer
invalid yaml here: [ unclosed
---

# Content

```prompt
agent: manager
model: claude-sonnet-4

Some prompt text
```

**Expected vs Actual**:
- YAML syntax errors: Should PyMarkdown catch?
- Custom fenced blocks: PyMarkdown definitely won't validate
- Required fields: Custom validation needed (agent, model, etc.)

**Conclusion Path**:
- If PyMarkdown validates YAML frontmatter → Replace YAML parsing in our validator
- Custom fenced blocks (.prompt, .skill) → Keep custom validator for these
- Required fields/schema validation → Always need custom logic (Pydantic models)

**Decision Matrix**:
| Feature | PyMarkdown | Custom Validator | Keep Custom? |
|---------|------------|------------------|--------------|
| YAML syntax | ? (research) | ✅ Yes | Maybe |
| `.prompt` blocks | ❌ No | ✅ Yes | **Yes** |
| `.skill` blocks | ❌ No | ✅ Yes | **Yes** |
| Required fields | ❌ No | ✅ Yes | **Yes** |
| Schema validation | ❌ No | ✅ Yes (Pydantic) | **Yes** |

**Likely Outcome**: Keep custom frontmatter validator, possibly use PyMarkdown for basic YAML syntax if available.

---

## :dart: Action Plan

### Phase 1: Fix Command (High Priority)

1. **Investigate fixer implementations**
   - Read 5-10 fixer files in `src/cmrlab/utils/fixers/`
   - Identify how `fix_count` is calculated
   - Find where content comparison should happen

2. **Choose fix approach**
   - Option A: Modify each fixer to compare content
   - Option B: Modify orchestrator to recalculate after all fixers
   - Option C: Simple fix - zero out count when no change

3. **Implement fix**
   - Update DocsFixerOrchestrator.fix_file()
   - Add test for false positive detection
   - Verify with test case (already-correct file reports 0 fixes)

4. **Document behavior**
   - Update AUTO_FIX_CAPABILITIES.md
   - Add note about fix counting methodology

### Phase 2: Rule Display (Medium Priority)

1. **Audit MarkdownLintValidator.validate()**
   - Verify all PyMarkdownApi results converted
   - Check severity mapping is complete
   - Ensure no silent failures

2. **Test with all rules enabled**
   - Create comprehensive test file
   - Temporarily enable all 50+ rules
   - Verify all violations reported

3. **Add rule status command**
   - `cmr config markdown rules` - show enabled/disabled rules
   - `cmr config markdown rules --all` - show all available rules
   - Help users understand what's being checked

### Phase 3: Table Validation Research (Low Priority)

1. **PyMarkdown investigation**
   - Check GitHub issues and docs
   - Review source code if needed
   - Test cases with various table formats

2. **Decision point**
   - If PyMarkdown has table rules: Enable them
   - If not: Document MD013 as table detection method
   - Consider custom TableValidator if needed (future)

3. **Document findings**
   - Update TABLE_ISSUE_DETECTION.md
   - Explain limitations of MD013 approach
   - Suggest workarounds for complex table validation

### Phase 4: Frontmatter Research (Low Priority)

1. **PyMarkdown YAML support**
   - Test with YAML frontmatter files
   - Check if syntax errors detected

2. **Integration decision**
   - If PyMarkdown validates YAML → Use it for syntax
   - Keep custom validator for:
     - `.prompt` / `.skill` blocks (always custom)
     - Required fields validation (always custom)
     - Schema/Pydantic validation (always custom)

3. **Possible optimization**
   - Move YAML syntax checking to PyMarkdown (if supported)
   - Keep schema/field validation custom
   - Reduce code duplication

---

## Expected Timeline

- **Phase 1 (Fix Command)**: 2-4 hours
- **Phase 2 (Rule Display)**: 1-2 hours  
- **Phase 3 (Table Research)**: 1-2 hours
- **Phase 4 (Frontmatter Research)**: 1-2 hours

**Total**: 5-10 hours implementation + testing

---

## Success Criteria

- [ ] `cmr docs fix` reports 0 fixes when no changes made
- [ ] All PyMarkdown rule violations visible in validation output
- [ ] Documented: PyMarkdown table validation capabilities (or lack thereof)
- [ ] Documented: PyMarkdown frontmatter support decision
- [ ] Clear guidance on when to use PyMarkdown vs custom validators
