#!/usr/bin/env python3
"""Performance benchmark: Old vs New documentation validation/fixing system.

Compares:
- Old: DocsValidator + DocsFixerOrchestrator (multiple file reads/writes)
- New: DocumentProcessor (single-pass architecture)

Metrics:
- Execution time
- File I/O operations (reads/writes)
- Memory usage
"""

import sys
import time
import tempfile
import shutil
from pathlib import Path
from typing import Tuple
import io

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from cmrlab.validators.docs_validator import DocsValidator
from cmrlab.utils.fixers import DocsFixerOrchestrator
from cmrlab.core.document_processor import DocumentProcessor
from cmrlab.core.template_config import TemplateConfig
from cmrlab.core.rule_factory import create_all_rules


class FileIOCounter:
    """Track file I/O operations."""
    
    def __init__(self):
        self.reads = 0
        self.writes = 0
        self._original_open = None
    
    def __enter__(self):
        self._original_open = open
        self.reads = 0
        self.writes = 0
        
        def counting_open(file, mode='r', *args, **kwargs):
            # Only count markdown file operations
            if isinstance(file, (str, Path)) and str(file).endswith('.md'):
                if 'r' in mode:
                    self.reads += 1
                elif 'w' in mode or 'a' in mode:
                    self.writes += 1
            return self._original_open(file, mode, *args, **kwargs)
        
        import builtins
        builtins.open = counting_open
        return self
    
    def __exit__(self, *args):
        import builtins
        builtins.open = self._original_open


def create_test_repo(base_dir: Path, num_files: int = 10) -> Path:
    """Create test repository with sample markdown files."""
    repo_dir = base_dir / "test_repo"
    repo_dir.mkdir(parents=True)
    
    # Create .chimera-lab directory
    chimera_dir = repo_dir / ".chimera-lab"
    chimera_dir.mkdir()
    
    # Create manifest with validation rules
    manifest = {
        "validation_rules": {
            "header_emoji_rules": {"enabled": True},
            "link_format": {"enabled": True},
            "ordered_lists": {"enabled": True},
            "code_block_format": {"enabled": True},
            "header_hierarchy": {"enabled": True},
            "toc": {"enabled": True}
        }
    }
    
    import json
    (chimera_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    
    # Create sample markdown files with various issues
    for i in range(num_files):
        content = f"""# Document {i}

This is test document {i}.

## Section 1

Some content here.

[Link to something](https://example.com)

1. First item
1. Second item
1. Third item

```
code without language
```

## Subsection

More content.

### Details

Final section.
"""
        (repo_dir / f"doc_{i:03d}.md").write_text(content)
    
    return repo_dir


def benchmark_old_system(repo_path: Path) -> Tuple[float, int, int]:
    """Benchmark old DocsValidator + DocsFixerOrchestrator system."""
    print("  Testing old system (DocsValidator + DocsFixerOrchestrator)...")
    
    # Validation phase
    with FileIOCounter() as counter:
        start_time = time.time()
        
        validator = DocsValidator(
            repo_root=repo_path,
            emoji_format="shortcode"
        )
        issues = validator.validate_all()
        
        # Fixing phase (dry-run equivalent)
        orchestrator = DocsFixerOrchestrator(
            repo_root=repo_path,
            emoji_format="shortcode"
        )
        
        md_files = list(repo_path.glob("*.md"))
        for file_path in md_files:
            orchestrator.fix_file(file_path, dry_run=True)
        
        elapsed = time.time() - start_time
        reads = counter.reads
        writes = counter.writes
    
    print(f"    Time: {elapsed:.3f}s")
    print(f"    File reads: {reads}")
    print(f"    File writes: {writes}")
    print(f"    Issues found: {len(issues)}")
    
    return elapsed, reads, writes


def benchmark_new_system(repo_path: Path) -> Tuple[float, int, int]:
    """Benchmark new DocumentProcessor single-pass system."""
    print("  Testing new system (DocumentProcessor)...")
    
    with FileIOCounter() as counter:
        start_time = time.time()
        
        config = TemplateConfig(repo_path)
        rules = create_all_rules(config)
        processor = DocumentProcessor(rules)
        
        md_files = list(repo_path.glob("*.md"))
        total_issues = 0
        
        for file_path in md_files:
            for issue, was_fixed in processor.process_file(file_path, mode='validate'):
                total_issues += 1
        
        elapsed = time.time() - start_time
        reads = counter.reads
        writes = counter.writes
    
    print(f"    Time: {elapsed:.3f}s")
    print(f"    File reads: {reads}")
    print(f"    File writes: {writes}")
    print(f"    Issues found: {total_issues}")
    
    return elapsed, reads, writes


def run_benchmark():
    """Run complete benchmark suite."""
    print("\n" + "="*70)
    print("PERFORMANCE BENCHMARK: Old vs New Documentation System")
    print("="*70)
    
    # Test with different file counts
    test_sizes = [10, 50]
    
    for num_files in test_sizes:
        print(f"\n📊 Test: {num_files} markdown files")
        print("-" * 70)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            repo_path = create_test_repo(Path(tmpdir), num_files)
            
            # Benchmark old system
            old_time, old_reads, old_writes = benchmark_old_system(repo_path)
            
            # Benchmark new system
            new_time, new_reads, new_writes = benchmark_new_system(repo_path)
            
            # Calculate improvements
            time_improvement = ((old_time - new_time) / old_time) * 100 if old_time > 0 else 0
            read_improvement = ((old_reads - new_reads) / old_reads) * 100 if old_reads > 0 else 0
            write_improvement = ((old_writes - new_writes) / old_writes) * 100 if old_writes > 0 else 0
            
            print(f"\n  📈 Improvements:")
            print(f"    Time: {time_improvement:+.1f}% ({old_time:.3f}s → {new_time:.3f}s)")
            print(f"    Reads: {read_improvement:+.1f}% ({old_reads} → {new_reads})")
            print(f"    Writes: {write_improvement:+.1f}% ({old_writes} → {new_writes})")
            print(f"    Total I/O: {((old_reads + old_writes) - (new_reads + new_writes))}")
    
    print("\n" + "="*70)
    print("✅ Benchmark complete!")
    print("="*70 + "\n")


if __name__ == "__main__":
    try:
        run_benchmark()
    except Exception as e:
        print(f"\n❌ Benchmark failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
