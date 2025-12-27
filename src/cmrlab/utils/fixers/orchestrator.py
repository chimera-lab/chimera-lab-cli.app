"""Orchestrator for documentation fixers.

Coordinates all fixers to apply multiple auto-corrections in sequence,
tracking fixes applied and providing summary reports.
"""

from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

from cmrlab.core.template_config import TemplateConfig
from cmrlab.utils.fixers.base import BaseFixer
from cmrlab.utils.fixers.headers import HeaderFixer
from cmrlab.utils.fixers.links import LinkFixer
from cmrlab.utils.fixers.markdown import MarkdownFixer
from cmrlab.utils.fixers.toc import TOCFixer


@dataclass
class FixerResult:
    """Result of running a single fixer."""
    
    fixer_name: str
    fixed_count: int
    success: bool
    error: Optional[str] = None


@dataclass
class FixerSummary:
    """Summary of all fixers applied to a file."""
    
    file_path: Path
    total_fixes: int
    results: List[FixerResult]
    
    def has_errors(self) -> bool:
        """Check if any fixer had errors."""
        return any(not r.success for r in self.results)


class DocsFixerOrchestrator:
    """Orchestrates all documentation fixers.
    
    Applies fixers in sequence and tracks results.
    """
    
    def __init__(self, repo_path: Path):
        """Initialize orchestrator.
        
        Args:
            repo_path: Path to repository root
        """
        self.repo_path = repo_path
        self.config = TemplateConfig(repo_path)
        
        # Initialize fixers
        self.fixers: List[BaseFixer] = [
            HeaderFixer(repo_path, self.config),
            LinkFixer(repo_path, self.config),
            MarkdownFixer(repo_path, self.config),
            TOCFixer(repo_path, self.config),
        ]
    
    def fix_content(self, content: str) -> Tuple[str, List[FixerResult]]:
        """Apply all fixers to markdown content.
        
        Args:
            content: Original markdown content
            
        Returns:
            Tuple of (fixed_content, list of results)
        """
        results: List[FixerResult] = []
        current_content = content
        
        for fixer in self.fixers:
            try:
                fixed_content, fix_count = fixer.fix(current_content)
                current_content = fixed_content
                
                results.append(FixerResult(
                    fixer_name=fixer.__class__.__name__,
                    fixed_count=fix_count,
                    success=True,
                ))
            except Exception as e:
                results.append(FixerResult(
                    fixer_name=fixer.__class__.__name__,
                    fixed_count=0,
                    success=False,
                    error=str(e),
                ))
        
        return current_content, results
    
    def fix_file(
        self, file_path: Path, dry_run: bool = False
    ) -> FixerSummary:
        """Apply all fixers to a markdown file.
        
        Args:
            file_path: Path to markdown file
            dry_run: If True, don't write changes to disk
            
        Returns:
            FixerSummary with results
        """
        if not file_path.exists():
            return FixerSummary(
                file_path=file_path,
                total_fixes=0,
                results=[FixerResult(
                    fixer_name="file_check",
                    fixed_count=0,
                    success=False,
                    error=f"File not found: {file_path}",
                )],
            )
        
        # Read original content
        original_content = file_path.read_text(encoding="utf-8")
        
        # Apply all fixers
        fixed_content, results = self.fix_content(original_content)
        
        # Count total fixes
        total_fixes = sum(r.fixed_count for r in results)
        
        # Write to file if changes and not dry-run
        if total_fixes > 0 and not dry_run and fixed_content != original_content:
            file_path.write_text(fixed_content, encoding="utf-8")
        
        return FixerSummary(
            file_path=file_path,
            total_fixes=total_fixes,
            results=results,
        )
    
    def fix_directory(
        self,
        directory: Path,
        pattern: str = "**/*.md",
        dry_run: bool = False,
        recursive: bool = True,
    ) -> List[FixerSummary]:
        """Apply all fixers to markdown files in directory.
        
        Args:
            directory: Path to directory
            pattern: Glob pattern for markdown files
            dry_run: If True, don't write changes
            recursive: If True, search recursively
            
        Returns:
            List of FixerSummary for each file
        """
        if not directory.exists():
            return []
        
        summaries: List[FixerSummary] = []
        
        # Find markdown files
        if recursive:
            markdown_files = directory.glob(pattern)
        else:
            # Non-recursive: only direct children
            markdown_files = directory.glob(pattern.replace("**", ""))
        
        for file_path in sorted(markdown_files):
            if file_path.is_file():
                summary = self.fix_file(file_path, dry_run=dry_run)
                summaries.append(summary)
        
        return summaries
    
    def get_summary(self, summaries: List[FixerSummary]) -> Dict:
        """Get overall summary of all fixes applied.
        
        Args:
            summaries: List of FixerSummary from fix operations
            
        Returns:
            Summary dict with stats
        """
        total_files = len(summaries)
        total_fixes = sum(s.total_fixes for s in summaries)
        files_with_fixes = sum(1 for s in summaries if s.total_fixes > 0)
        failed_files = sum(1 for s in summaries if s.has_errors())
        
        # Count by fixer type
        fixes_by_fixer: Dict[str, int] = {}
        for summary in summaries:
            for result in summary.results:
                if result.success:
                    fixes_by_fixer[result.fixer_name] = (
                        fixes_by_fixer.get(result.fixer_name, 0)
                        + result.fixed_count
                    )
        
        return {
            "total_files": total_files,
            "files_with_fixes": files_with_fixes,
            "total_fixes": total_fixes,
            "failed_files": failed_files,
            "fixes_by_fixer": fixes_by_fixer,
        }
