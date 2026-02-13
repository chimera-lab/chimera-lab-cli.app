# Single-Pass Architecture Migration

## Problem with Old System

The old validator/fixer system had serious performance issues:

1. **Multiple file reads**: Each validator read files independently
2. **Nested loops**: Files → Validators → Content scanning  
3. **Separate passes**: Validation ran completely separate from fixing
4. **No streaming**: All results collected before display
5. **Heavy comparisons**: Full content diff to detect changes

## New Architecture

### Core Concepts

**DocumentRule**: Unified test + fix in one class
```python
class DocumentRule:
    def test(content, file_path, context) -> List[Issue]:
        """Find issues, return list"""
        
    def fix(content, issue, context) -> str:
        """Fix one issue, return modified content"""
```

**DocumentProcessor**: Single-pass orchestrator
```python
def process_file(file_path, mode):
    content = read_once()  # Single read
    
    for rule in rules:
        issues = rule.test(content)
        for issue in issues:
            yield issue  # Streaming output
            if mode == 'fix':
                content = rule.fix(content, issue)
    
    if modified:
        write_once(content)  # Single write
```

### Benefits

✅ **Single I/O**: Read once, write once  
✅ **Streaming**: Report issues as found  
✅ **Unified**: Same rule handles test + fix  
✅ **No comparisons**: Track changes by rule applications  
✅ **Simple**: Less code, clearer logic

## Migration Path

### Phase 1: Core Architecture (DONE)

- [x] Create `DocumentRule` base class
- [x] Create `DocumentProcessor` 
- [x] Implement example rule (`HeaderEmojiRule`)
- [x] Test with real file - WORKING ✓

### Phase 2: Migrate Rules (COMPLETE) ✅

Priority order for migration:

1. **Simple rules** (line-by-line patterns):
   - [x] header_emoji.py → rules/header_emoji.py (Phase 1 example)
   - [x] links.py → rules/link_format.py ✓ (117 lines)
   - [x] ordered_lists.py → rules/ordered_list.py ✓ (124 lines)
   - [x] code_block_format.py → rules/code_block.py ✓ (144 lines)

2. **AST-based rules** (need parsed structure):
   - [x] headers.py (hierarchy) → rules/header_hierarchy.py ✓ (150 lines)
   - [x] toc.py → rules/toc.py ✓ (285 lines)

3. **External tool rules** (mdformat, pymarkdown):
   - [x] markdown.py → rules/mdformat.py ✓ (145 lines)
   - [x] markdown_lint.py → rules/pymarkdown_lint.py ✓ (293 lines)

**Rules Migrated**: 8/8 (100%) 🎉
**Lines of Code**: ~1,376 lines total (avg 172 lines/rule)
**Status**: ALL RULES MIGRATED

**Test Results** (16 issues found, 15 fixed):
- HeaderEmojiRule: 3 issues → 3 fixed ✓
- LinkFormatRule: 2 issues → 2 fixed ✓
- OrderedListRule: 2 issues → 2 fixed ✓
- CodeBlockFormatRule: 1 issue → 1 fixed ✓
- HeaderHierarchyRule: 1 issue → not fixable ✓
- TOCRule: 1 issue → 1 fixed ✓
- MdformatRule: 1 batch → 1 fixed ✓ (10 lines affected)  
- PymarkdownLintRule: 5 issues → 5 fixed ✓ (MD001, MD007, MD009, MD012)

### Phase 3: Update Commands (TODO)

Replace in `src/cmrlab/commands/docs.py`:

```python
# OLD
validator = DocsValidator(repo_path)
issues = validator.validate_all()
orchestrator = DocsFixerOrchestrator(repo_path)
orchestrator.fix_directory()

# NEW
processor = DocumentProcessor(get_all_rules(config))
for issue, fixed in processor.process_file(path, mode):
    console.print(issue)  # Streaming output!
```

### Phase 4: Cleanup (TODO)

Delete old system:
- `src/cmrlab/validators/` (except base classes needed by legacy)
- `src/cmrlab/utils/fixers/` (except kept for compatibility)
- `src/cmrlab/utils/fixers/orchestrator.py`

## Current Status

**Working**: New architecture demonstrated with HeaderEmojiRule
- Single file read ✓
- Streaming output ✓
- Immediate fix ✓
- Single file write ✓

**Next Step**: Migrate 2-3 more rules to prove approach scales

## Testing

```bash
# Test new architecture
python -m cmrlab.rules.test_architecture file.md validate
python -m cmrlab.rules.test_architecture file.md fix

# Compare performance
time cmr docs validate README.md  # Old system
time python -m cmrlab.rules.test_architecture README.md validate  # New system
```

## Notes

- Keep old system until migration complete
- Run both in parallel during transition
- Batch rules (mdformat, pymarkdown) need special handling
- Config loading stays the same
- Rich console output stays the same
