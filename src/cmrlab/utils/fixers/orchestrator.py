"""Orchestrator for documentation fixers with emoji normalization.

Coordinates all fixers to apply multiple auto-corrections in sequence,
tracking fixes applied and providing summary reports. Automatically converts
Unicode emojis to shortcodes before processing.
"""

from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import time

from cmrlab.core.template_config import TemplateConfig
from cmrlab.core.file_filter import get_markdown_files
from cmrlab.core.file_processor import UnifiedFileProcessor
from cmrlab.utils.fixers.base import BaseFixer
from cmrlab.utils.fixers.emoji_format import EmojiFormatFixer
from cmrlab.utils.fixers.header_emoji_rules import HeaderEmojiRulesFixer
from cmrlab.utils.fixers.headers import HeaderFixer
from cmrlab.utils.fixers.links import LinkFixer
from cmrlab.utils.fixers.markdown import MarkdownFixer
from cmrlab.utils.fixers.markdown_lint import MarkdownLintFixer
from cmrlab.utils.fixers.submodules import SubmodulesFixer
from cmrlab.utils.fixers.toc import TOCFixer
from cmrlab.utils.fixers.ordered_lists import OrderedListFixer
from cmrlab.utils.fixers.code_block_format import CodeBlockFormatFixer
from cmrlab.utils.emoji import normalize_text_to_shortcodes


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
    """File-Centric Documentation Fixers Orchestrator.
    
    File-Centric Architecture (v0.4.0+):
    - Process each markdown file once through all applicable fixers
    - Use shared UnifiedFileProcessor for caching
    - Apply fixers in correct sequence per file
    - Eliminate redundant file I/O operations
    - Maintain fixer ordering for consistency
    
    Performance improvement expected: 30-50% over fixer-centric approach.
    """
    
    def __init__(self, repo_path: Path, emoji_format: str = "shortcode"):
        """Initialize file-centric orchestrator.
        
        Args:
            repo_path: Path to repository root
            emoji_format: Emoji output format ('shortcode' or 'unicode')
        """
        self.repo_path = repo_path
        self.config = TemplateConfig(repo_path)
        self.timings: Dict[str, float] = {}
        self.emoji_format = emoji_format
        
        # File-Centric Processing Components
        self.file_processor = UnifiedFileProcessor(repo_path)
        
        # Initialize content-based fixers (operate on content strings)
        # Order matters: emoji format → header emoji rules → headers → links → markdown formatting → ordered lists → code blocks → TOC generation
        self.content_fixers: List[BaseFixer] = [
            EmojiFormatFixer(repo_path, self.config),
            HeaderEmojiRulesFixer(repo_path, self.config),
            HeaderFixer(repo_path, self.config),
            LinkFixer(repo_path, self.config),
            MarkdownFixer(repo_path, self.config),
            OrderedListFixer(repo_path, self.config),
            CodeBlockFormatFixer(repo_path, self.config),
            TOCFixer(repo_path, self.config),
        ]

        if self.config.validation_rules.submodules.auto_generate_section:
            self.content_fixers.append(SubmodulesFixer(repo_path, self.config))
        
        # Initialize file-based fixer (pymarkdownlnt operates on files)
        # Run this AFTER content-based fixers as final cleanup pass
        self.file_fixer = MarkdownLintFixer(repo_path, self.config)
    
    def fix_content(self, content: str) -> Tuple[str, List[FixerResult]]:
        """Apply all content-based fixers to markdown content.
        
        Optimized version using cached patterns from UnifiedFileProcessor.
        
        Args:
            content: Original markdown content
            
        Returns:
            Tuple of (fixed_content, list of results)
        """
        results: List[FixerResult] = []
        current_content = content
        
        for fixer in self.content_fixers:
            try:
                start = time.perf_counter()
                fixed_content, fix_count = fixer.fix(current_content)
                current_content = fixed_content
                elapsed = time.perf_counter() - start
                name = fixer.__class__.__name__
                self.timings[name] = self.timings.get(name, 0.0) + elapsed
                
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
        """Apply all fixers to a markdown file using file-centric approach.
        
        File-Centric Optimization:
        - Use cached content from UnifiedFileProcessor
        - Skip processing if file is empty or minimal
        - Apply all content fixers in sequence
        - Apply file-based fixer as final cleanup
        - Invalidate cache after modifications
        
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
        
        # Use cached content from UnifiedFileProcessor
        try:
            original_content = self.file_processor.get_cached_content(file_path)
        except Exception as e:
            return FixerSummary(
                file_path=file_path,
                total_fixes=0,
                results=[FixerResult(
                    fixer_name="file_read",
                    fixed_count=0,
                    success=False,
                    error=f"Failed to read file: {e}",
                )],
            )
        
        # Convert all Unicode emojis to shortcodes before processing
        # (skip if user wants unicode output)
        if self.emoji_format == "shortcode":
            original_content = normalize_text_to_shortcodes(original_content)
        
        # Early exit for empty or minimal files
        if not original_content or self.file_processor.is_empty_or_minimal(file_path):
            return FixerSummary(
                file_path=file_path,
                total_fixes=0,
                results=[],
            )
        
        # Apply all content-based fixers
        fixed_content, results = self.fix_content(original_content)
        
        # Convert shortcodes to unicode if requested
        if self.emoji_format == "unicode":
            # Use custom mapping from EmojiFormatFixer for chimera-lab specific shortcodes
            from cmrlab.utils.fixers.emoji_format import EmojiFormatFixer
            shortcode_to_emoji = {v: k for k, v in EmojiFormatFixer.EMOJI_TO_SHORTCODE.items()}
            for shortcode, emoji_char in shortcode_to_emoji.items():
                fixed_content = fixed_content.replace(shortcode, emoji_char)
            
            # Also try emoji library for any remaining standard shortcodes
            from cmrlab.utils.emoji import normalize_shortcodes_to_emoji
            fixed_content = normalize_shortcodes_to_emoji(fixed_content)
        
        # Check if content actually changed
        content_changed = fixed_content != original_content
        
        # Only count fixes if content was actually modified
        # This prevents reporting "fixes" when no validation errors exist
        total_fixes = sum(r.fixed_count for r in results) if content_changed else 0
        
        # Write to file if changes and not dry-run
        if content_changed and not dry_run:
            file_path.write_text(fixed_content, encoding="utf-8")
            # Invalidate cache after modification
            self.file_processor.invalidate_cache(file_path)
        
        # Apply file-based markdown linting fixes (pymarkdownlnt)
        # This runs AFTER content-based fixers to clean up formatting
        # Only run if content was actually changed by previous fixers
        if content_changed and not dry_run and self.file_fixer.is_enabled():
            try:
                start = time.perf_counter()
                lint_fixes = self.file_fixer.fix_file(file_path)
                elapsed = time.perf_counter() - start
                name = self.file_fixer.__class__.__name__
                self.timings[name] = self.timings.get(name, 0.0) + elapsed
                
                if lint_fixes > 0:
                    results.append(FixerResult(
                        fixer_name="MarkdownLintFixer",
                        fixed_count=lint_fixes,
                        success=True,
                    ))
                    total_fixes += lint_fixes
            except Exception as e:
                results.append(FixerResult(
                    fixer_name="MarkdownLintFixer",
                    fixed_count=0,
                    success=False,
                    error=str(e),
                ))
        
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
        """Apply all fixers to markdown files in directory using file-centric approach.
        
        File-Centric Optimization:
        - Use unified file discovery from UnifiedFileProcessor
        - Process files with shared cache
        - Skip empty or minimal files early
        - Batch process for better performance
        
        Respects .gitignore and skips submodules.
        
        Args:
            directory: Directory to process
            pattern: File pattern to match
            dry_run: If True, don't write changes
            recursive: If True, process subdirectories
            
        Returns:
            List of FixerSummary for each processed file
        """
        if not directory.exists():
            return []

        summaries: List[FixerSummary] = []

        # Use optimized file discovery
        md_files = self.file_processor.get_markdown_files()
        
        # Filter files based on directory scope and pattern
        filtered_files: List[Path] = []
        for file_path in md_files:
            # Check if file is under the target directory
            try:
                rel_path = file_path.relative_to(directory)
            except ValueError:
                continue  # File not under target directory
            
            # Apply recursion filter
            if not recursive and len(rel_path.parts) > 1:
                continue
            
            # Apply pattern matching if pattern is specified
            if pattern:
                rel_str = str(rel_path)
                if file_path.match(pattern) or rel_str == pattern or rel_str.endswith(pattern.replace("**/", "")):
                    filtered_files.append(file_path)
            else:
                # No pattern specified, include all files
                filtered_files.append(file_path)

        # File-centric processing: process each file once through all fixers
        for file_path in sorted(filtered_files):
            # Skip empty files early using cached analysis
            if self.file_processor.is_empty_or_minimal(file_path):
                continue
                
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
