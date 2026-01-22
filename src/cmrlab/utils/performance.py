"""Performance profiler for documentation validation and fixing operations.

This module provides detailed performance metrics and profiling capabilities
for tracking the effectiveness of optimization strategies.
"""

import time
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from collections import defaultdict
import json

from cmrlab.core.file_processor import UnifiedFileProcessor
from cmrlab.types.validation import ValidationIssue


@dataclass
class ValidationMetrics:
    """Metrics for a validation operation."""
    
    validator_name: str
    file_count: int
    issue_count: int
    execution_time: float
    cache_hit_ratio: float
    files_processed: List[str] = field(default_factory=list)
    early_exit_count: int = 0
    error_count: int = 0


@dataclass
class FixerMetrics:
    """Metrics for a fixer operation."""
    
    fixer_name: str
    file_count: int
    fix_count: int
    execution_time: float
    cache_hit_ratio: float
    files_processed: List[str] = field(default_factory=list)
    early_exit_count: int = 0
    error_count: int = 0


@dataclass
class PerformanceReport:
    """Comprehensive performance report."""
    
    operation_type: str  # "validation" or "fixing"
    total_time: float
    file_count: int
    total_issues_or_fixes: int
    validation_metrics: List[ValidationMetrics] = field(default_factory=list)
    fixer_metrics: List[FixerMetrics] = field(default_factory=list)
    cache_stats: Dict[str, Any] = field(default_factory=dict)
    file_processing_stats: Dict[str, Any] = field(default_factory=dict)
    
    
class PerformanceProfiler:
    """Profiles performance of documentation validation and fixing operations.
    
    Provides detailed timing, caching, and efficiency metrics to help
    identify bottlenecks and measure optimization improvements.
    
    Features:
    - Per-validator/fixer timing and metrics
    - Cache hit ratio tracking
    - Early exit effectiveness
    - File processing statistics
    - Comparative performance reporting
    - Export to JSON for analysis
    
    Example usage:
    
        profiler = PerformanceProfiler()
        
        # Start profiling
        with profiler.profile_validation() as session:
            # Run validators...
            session.record_validator_metrics("LinkValidator", metrics)
            
        # Get report
        report = profiler.get_report()
        print(f"Total time: {report.total_time:.2f}s")
    """
    
    def __init__(self, repo_path: Optional[Path] = None):
        """Initialize performance profiler.
        
        Args:
            repo_path: Repository path for file processor integration
        """
        self.repo_path = repo_path
        self.file_processor: Optional[UnifiedFileProcessor] = None
        
        if repo_path:
            self.file_processor = UnifiedFileProcessor(repo_path)
        
        # Performance tracking
        self._operation_start: Optional[float] = None
        self._current_metrics: List[Union[ValidationMetrics, FixerMetrics]] = []
        self._operation_type: Optional[str] = None
        
        # Historical data
        self._reports: List[PerformanceReport] = []
    
    def start_operation(self, operation_type: str) -> None:
        """Start profiling an operation.
        
        Args:
            operation_type: "validation" or "fixing"
        """
        self._operation_start = time.perf_counter()
        self._operation_type = operation_type
        self._current_metrics = []
    
    def record_validator_metrics(
        self,
        validator_name: str,
        files_processed: List[Path],
        issues: List[ValidationIssue],
        execution_time: float,
        early_exit_count: int = 0,
        error_count: int = 0
    ) -> None:
        """Record metrics for a validator.
        
        Args:
            validator_name: Name of the validator
            files_processed: List of files processed
            issues: List of validation issues found
            execution_time: Time taken to execute
            early_exit_count: Number of files that exited early
            error_count: Number of errors encountered
        """
        # Calculate cache hit ratio
        cache_hit_ratio = 0.0
        if self.file_processor:
            stats = self.file_processor.get_cache_stats()
            cache_hit_ratio = stats.get('content_hit_ratio', 0.0)
        
        metrics = ValidationMetrics(
            validator_name=validator_name,
            file_count=len(files_processed),
            issue_count=len(issues),
            execution_time=execution_time,
            cache_hit_ratio=cache_hit_ratio,
            files_processed=[str(f) for f in files_processed],
            early_exit_count=early_exit_count,
            error_count=error_count
        )
        
        self._current_metrics.append(metrics)
    
    def record_fixer_metrics(
        self,
        fixer_name: str,
        files_processed: List[Path],
        fix_count: int,
        execution_time: float,
        early_exit_count: int = 0,
        error_count: int = 0
    ) -> None:
        """Record metrics for a fixer.
        
        Args:
            fixer_name: Name of the fixer
            files_processed: List of files processed
            fix_count: Number of fixes applied
            execution_time: Time taken to execute
            early_exit_count: Number of files that exited early
            error_count: Number of errors encountered
        """
        # Calculate cache hit ratio
        cache_hit_ratio = 0.0
        if self.file_processor:
            stats = self.file_processor.get_cache_stats()
            cache_hit_ratio = stats.get('content_hit_ratio', 0.0)
        
        metrics = FixerMetrics(
            fixer_name=fixer_name,
            file_count=len(files_processed),
            fix_count=fix_count,
            execution_time=execution_time,
            cache_hit_ratio=cache_hit_ratio,
            files_processed=[str(f) for f in files_processed],
            early_exit_count=early_exit_count,
            error_count=error_count
        )
        
        self._current_metrics.append(metrics)
    
    def finish_operation(self) -> PerformanceReport:
        """Finish profiling operation and generate report.
        
        Returns:
            Performance report with detailed metrics
        """
        if self._operation_start is None:
            raise RuntimeError("No operation in progress")
        
        total_time = time.perf_counter() - self._operation_start
        
        # Separate metrics by type
        validation_metrics = [m for m in self._current_metrics if isinstance(m, ValidationMetrics)]
        fixer_metrics = [m for m in self._current_metrics if isinstance(m, FixerMetrics)]
        
        # Calculate totals
        if self._operation_type == "validation":
            total_items = sum(m.issue_count for m in validation_metrics)
            file_count = len(set().union(*[m.files_processed for m in validation_metrics])) if validation_metrics else 0
        else:
            total_items = sum(m.fix_count for m in fixer_metrics)
            file_count = len(set().union(*[m.files_processed for m in fixer_metrics])) if fixer_metrics else 0
        
        # Get cache stats
        cache_stats = {}
        if self.file_processor:
            cache_stats = self.file_processor.get_cache_stats()
        
        # File processing stats
        file_processing_stats = self._calculate_file_processing_stats()
        
        report = PerformanceReport(
            operation_type=self._operation_type,
            total_time=total_time,
            file_count=file_count,
            total_issues_or_fixes=total_items,
            validation_metrics=validation_metrics,
            fixer_metrics=fixer_metrics,
            cache_stats=cache_stats,
            file_processing_stats=file_processing_stats
        )
        
        self._reports.append(report)
        return report
    
    def _calculate_file_processing_stats(self) -> Dict[str, Any]:
        """Calculate file processing statistics."""
        stats = {}
        
        if not self._current_metrics:
            return stats
        
        # Calculate processing efficiency
        total_files = sum(m.file_count for m in self._current_metrics)
        total_early_exits = sum(getattr(m, 'early_exit_count', 0) for m in self._current_metrics)
        total_errors = sum(getattr(m, 'error_count', 0) for m in self._current_metrics)
        
        stats['total_files_processed'] = total_files
        stats['early_exit_count'] = total_early_exits
        stats['early_exit_ratio'] = total_early_exits / total_files if total_files > 0 else 0
        stats['error_count'] = total_errors
        stats['error_ratio'] = total_errors / total_files if total_files > 0 else 0
        
        # Processing speed metrics
        if self._operation_start:
            total_time = time.perf_counter() - self._operation_start
            stats['files_per_second'] = total_files / total_time if total_time > 0 else 0
            stats['average_time_per_file'] = total_time / total_files if total_files > 0 else 0
        
        return stats
    
    def get_latest_report(self) -> Optional[PerformanceReport]:
        """Get the most recent performance report.
        
        Returns:
            Latest performance report or None if no reports available
        """
        return self._reports[-1] if self._reports else None
    
    def get_historical_reports(self) -> List[PerformanceReport]:
        """Get all historical performance reports.
        
        Returns:
            List of all performance reports
        """
        return self._reports.copy()
    
    def compare_reports(
        self,
        baseline_report: PerformanceReport,
        current_report: PerformanceReport
    ) -> Dict[str, Any]:
        """Compare two performance reports.
        
        Args:
            baseline_report: Baseline report for comparison
            current_report: Current report to compare against baseline
            
        Returns:
            Comparison metrics and improvements
        """
        comparison = {
            'time_improvement': {
                'baseline': baseline_report.total_time,
                'current': current_report.total_time,
                'improvement_seconds': baseline_report.total_time - current_report.total_time,
                'improvement_percentage': (
                    (baseline_report.total_time - current_report.total_time) / baseline_report.total_time * 100
                    if baseline_report.total_time > 0 else 0
                )
            },
            'file_processing': {
                'baseline_files': baseline_report.file_count,
                'current_files': current_report.file_count,
                'baseline_fps': baseline_report.file_processing_stats.get('files_per_second', 0),
                'current_fps': current_report.file_processing_stats.get('files_per_second', 0)
            },
            'cache_efficiency': {
                'baseline_hit_ratio': baseline_report.cache_stats.get('content_hit_ratio', 0),
                'current_hit_ratio': current_report.cache_stats.get('content_hit_ratio', 0)
            },
            'early_exit_effectiveness': {
                'baseline_ratio': baseline_report.file_processing_stats.get('early_exit_ratio', 0),
                'current_ratio': current_report.file_processing_stats.get('early_exit_ratio', 0)
            }
        }
        
        return comparison
    
    def export_report(self, report: PerformanceReport, output_path: Path) -> None:
        """Export performance report to JSON file.
        
        Args:
            report: Performance report to export
            output_path: Path to output JSON file
        """
        report_dict = {
            'operation_type': report.operation_type,
            'total_time': report.total_time,
            'file_count': report.file_count,
            'total_issues_or_fixes': report.total_issues_or_fixes,
            'validation_metrics': [
                {
                    'validator_name': m.validator_name,
                    'file_count': m.file_count,
                    'issue_count': m.issue_count,
                    'execution_time': m.execution_time,
                    'cache_hit_ratio': m.cache_hit_ratio,
                    'early_exit_count': m.early_exit_count,
                    'error_count': m.error_count,
                    'files_processed': m.files_processed
                } for m in report.validation_metrics
            ],
            'fixer_metrics': [
                {
                    'fixer_name': m.fixer_name,
                    'file_count': m.file_count,
                    'fix_count': m.fix_count,
                    'execution_time': m.execution_time,
                    'cache_hit_ratio': m.cache_hit_ratio,
                    'early_exit_count': m.early_exit_count,
                    'error_count': m.error_count,
                    'files_processed': m.files_processed
                } for m in report.fixer_metrics
            ],
            'cache_stats': report.cache_stats,
            'file_processing_stats': report.file_processing_stats
        }
        
        output_path.write_text(json.dumps(report_dict, indent=2))
    
    def print_summary(self, report: PerformanceReport) -> None:
        """Print a human-readable summary of the performance report.
        
        Args:
            report: Performance report to summarize
        """
        print(f"\n📊 Performance Report - {report.operation_type.title()}")
        print("=" * 50)
        
        # Overall metrics
        print(f"⏱️  Total time: {report.total_time:.3f}s")
        print(f"📁 Files processed: {report.file_count}")
        
        if report.operation_type == "validation":
            print(f"🐛 Total issues: {report.total_issues_or_fixes}")
        else:
            print(f"🔧 Total fixes: {report.total_issues_or_fixes}")
        
        # Performance metrics
        fps = report.file_processing_stats.get('files_per_second', 0)
        avg_time = report.file_processing_stats.get('average_time_per_file', 0)
        print(f"⚡ Processing speed: {fps:.1f} files/second")
        print(f"📈 Average time per file: {avg_time:.3f}s")
        
        # Cache efficiency
        hit_ratio = report.cache_stats.get('content_hit_ratio', 0)
        cached_files = report.cache_stats.get('cached_files', 0)
        print(f"💾 Cache hit ratio: {hit_ratio:.1%}")
        print(f"🗄️  Files in cache: {cached_files}")
        
        # Early exit effectiveness
        early_exit_ratio = report.file_processing_stats.get('early_exit_ratio', 0)
        early_exit_count = report.file_processing_stats.get('early_exit_count', 0)
        print(f"⏩ Early exits: {early_exit_count} ({early_exit_ratio:.1%})")
        
        # Per-component breakdown
        if report.validation_metrics:
            print(f"\n🔍 Validator Performance:")
            for metrics in sorted(report.validation_metrics, key=lambda x: x.execution_time, reverse=True):
                print(f"  • {metrics.validator_name}: {metrics.execution_time:.3f}s "
                      f"({metrics.issue_count} issues, {metrics.file_count} files)")
        
        if report.fixer_metrics:
            print(f"\n🔧 Fixer Performance:")
            for metrics in sorted(report.fixer_metrics, key=lambda x: x.execution_time, reverse=True):
                print(f"  • {metrics.fixer_name}: {metrics.execution_time:.3f}s "
                      f"({metrics.fix_count} fixes, {metrics.file_count} files)")
        
        print("=" * 50)


class ProfiledOperation:
    """Context manager for profiled operations."""
    
    def __init__(self, profiler: PerformanceProfiler, operation_type: str):
        self.profiler = profiler
        self.operation_type = operation_type
    
    def __enter__(self):
        self.profiler.start_operation(self.operation_type)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.report = self.profiler.finish_operation()
    
    def record_validator(self, *args, **kwargs):
        """Record validator metrics."""
        self.profiler.record_validator_metrics(*args, **kwargs)
    
    def record_fixer(self, *args, **kwargs):
        """Record fixer metrics."""
        self.profiler.record_fixer_metrics(*args, **kwargs)


# Convenience functions for easy integration
def profile_validation(repo_path: Path) -> ProfiledOperation:
    """Create profiled validation operation.
    
    Args:
        repo_path: Repository path
        
    Returns:
        Context manager for profiled validation
    """
    profiler = PerformanceProfiler(repo_path)
    return ProfiledOperation(profiler, "validation")


def profile_fixing(repo_path: Path) -> ProfiledOperation:
    """Create profiled fixing operation.
    
    Args:
        repo_path: Repository path
        
    Returns:
        Context manager for profiled fixing
    """
    profiler = PerformanceProfiler(repo_path)
    return ProfiledOperation(profiler, "fixing")
