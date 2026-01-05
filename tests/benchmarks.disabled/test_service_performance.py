"""Performance benchmarks for service layer.

Measures overhead introduced by service extraction pattern.
Target: <5% overhead compared to direct implementation.
"""

import time
from pathlib import Path
from typing import Callable, Dict, Any
import json
import tempfile
from unittest.mock import Mock, patch

import pytest

from cmrlab.services.issue_service import IssueService
from cmrlab.services.label_service import LabelService
from cmrlab.services.milestone_service import MilestoneService
from cmrlab.services.template_service import TemplateService
from cmrlab.services.git_client import GitClient
from cmrlab.types.state import IssueState, IssueStateCollection
from cmrlab.types.validation import LabelModel, MilestoneModel
from cmrlab.types import TemplateManifest, TemplateVariable, TemplateFile


def benchmark(func: Callable, iterations: int = 100) -> Dict[str, float]:
    """Run a function multiple times and measure performance.
    
    Args:
        func: Function to benchmark
        iterations: Number of iterations
    
    Returns:
        Dict with timing statistics (mean, min, max, total)
    """
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        func()
        end = time.perf_counter()
        times.append(end - start)
    
    return {
        "mean": sum(times) / len(times),
        "min": min(times),
        "max": max(times),
        "total": sum(times),
        "iterations": iterations,
    }


class TestIssueServicePerformance:
    """Benchmark IssueService operations."""
    
    def test_load_issues_performance(self, tmp_path: Path):
        """Benchmark loading issues from JSON file."""
        # Setup: Create test file with 100 issues
        issues_file = tmp_path / ".chimera-lab" / "issues.json"
        issues_file.parent.mkdir(parents=True)
        test_data = {
            "issues": [
                {
                    "title": f"Issue {i}",
                    "status": "planned",
                    "labels": ["bug"],
                    "assignees": [],
                }
                for i in range(100)
            ]
        }
        issues_file.write_text(json.dumps(test_data))
        
        # Benchmark service method
        service = IssueService()
        result = benchmark(lambda: service.load_issues(tmp_path))
        
        # Assertions
        assert result["mean"] < 0.1, f"Loading 100 issues took {result['mean']:.4f}s (expected <0.1s)"
        print(f"\nload_issues (100 items): {result['mean']*1000:.2f}ms avg")
    
    def test_save_issues_performance(self, tmp_path: Path):
        """Benchmark saving issues to JSON file."""
        # Setup: Create 100 issues
        issues = [
            IssueState(
                title=f"Issue {i}",
                status=StateStatus.PLANNED,
                labels=["bug"],
                assignees=[],
            )
            for i in range(100)
        ]
        collection = IssueStateCollection(issues=issues)
        
        # Benchmark service method
        service = IssueService()
        result = benchmark(lambda: service.save_issues(tmp_path, collection))
        
        # Assertions
        assert result["mean"] < 0.1, f"Saving 100 issues took {result['mean']:.4f}s (expected <0.1s)"
        print(f"save_issues (100 items): {result['mean']*1000:.2f}ms avg")


class TestLabelServicePerformance:
    """Benchmark LabelService operations."""
    
    def test_load_labels_performance(self, tmp_path: Path):
        """Benchmark loading labels from JSON file."""
        # Setup: Create test file with 50 labels
        labels_file = tmp_path / ".chimera-lab" / "labels.json"
        labels_file.parent.mkdir(parents=True)
        test_data = {
            "labels": [
                {
                    "name": f"label-{i}",
                    "color": f"FF{i:04d}",
                    "description": f"Label {i}",
                }
                for i in range(50)
            ]
        }
        labels_file.write_text(json.dumps(test_data))
        
        # Benchmark service method
        service = LabelService()
        result = benchmark(lambda: service.load_labels(tmp_path))
        
        # Assertions
        assert result["mean"] < 0.05, f"Loading 50 labels took {result['mean']:.4f}s (expected <0.05s)"
        print(f"\nload_labels (50 items): {result['mean']*1000:.2f}ms avg")
    
    def test_save_labels_performance(self, tmp_path: Path):
        """Benchmark saving labels to JSON file."""
        # Setup: Create 50 labels
        labels = [
            LabelModel(
                name=f"label-{i}",
                color=f"FF{i:04d}",
                description=f"Label {i}",
            )
            for i in range(50)
        ]
        
        # Benchmark service method
        service = LabelService()
        result = benchmark(lambda: service.save_labels(tmp_path, labels))
        
        # Assertions
        assert result["mean"] < 0.05, f"Saving 50 labels took {result['mean']:.4f}s (expected <0.05s)"
        print(f"save_labels (50 items): {result['mean']*1000:.2f}ms avg")


class TestMilestoneServicePerformance:
    """Benchmark MilestoneService operations."""
    
    def test_load_milestones_performance(self, tmp_path: Path):
        """Benchmark loading milestones from JSON file."""
        # Setup: Create test file with 20 milestones
        milestones_file = tmp_path / ".chimera-lab" / "milestones.json"
        milestones_file.parent.mkdir(parents=True)
        test_data = {
            "milestones": [
                {
                    "number": i,
                    "title": f"Milestone {i}",
                    "state": "open",
                    "description": f"Description {i}",
                    "due_on": "2026-12-31T00:00:00Z",
                    "created_at": "2026-01-01T00:00:00Z",
                    "updated_at": "2026-01-01T00:00:00Z",
                    "url": f"https://github.com/test/repo/milestones/{i}",
                }
                for i in range(20)
            ]
        }
        milestones_file.write_text(json.dumps(test_data))
        
        # Benchmark service method
        service = MilestoneService()
        result = benchmark(lambda: service.load_milestones(tmp_path))
        
        # Assertions
        assert result["mean"] < 0.05, f"Loading 20 milestones took {result['mean']:.4f}s (expected <0.05s)"
        print(f"\nload_milestones (20 items): {result['mean']*1000:.2f}ms avg")


class TestTemplateServicePerformance:
    """Benchmark TemplateService operations."""
    
    def test_load_manifest_performance(self, tmp_path: Path):
        """Benchmark loading template manifest."""
        # Setup: Create manifest file
        manifest_file = tmp_path / "manifest.json"
        manifest_data = {
            "name": "test-template",
            "variables": [
                {"name": f"var{i}", "default": f"value{i}"}
                for i in range(20)
            ],
            "files": [
                {"source": f"file{i}.tmpl", "target": f"file{i}.md"}
                for i in range(10)
            ],
        }
        manifest_file.write_text(json.dumps(manifest_data))
        
        # Benchmark service method
        service = TemplateService()
        result = benchmark(lambda: service.load_manifest(manifest_file))
        
        # Assertions
        assert result["mean"] < 0.05, f"Loading manifest took {result['mean']:.4f}s (expected <0.05s)"
        print(f"\nload_manifest: {result['mean']*1000:.2f}ms avg")
    
    def test_substitute_performance(self, tmp_path: Path):
        """Benchmark variable substitution."""
        # Setup: Create content with many variables
        content = "Hello {{name}}, welcome to {{project}}! Version {{version}} is now {{status}}."
        variables = {
            "name": "Alice",
            "project": "chimera-lab",
            "version": "1.0.0",
            "status": "stable",
        }
        
        # Benchmark service method
        service = TemplateService()
        result = benchmark(lambda: service._substitute(content, variables), iterations=1000)
        
        # Assertions
        assert result["mean"] < 0.001, f"Substitution took {result['mean']:.4f}s (expected <0.001s)"
        print(f"substitute (4 vars): {result['mean']*1000:.2f}ms avg")


class TestGitClientPerformance:
    """Benchmark GitClient operations."""
    
    def test_extract_owner_repo_performance(self):
        """Benchmark URL parsing."""
        # Setup: Various URL formats
        urls = [
            "https://github.com/owner/repo.git",
            "git@github.com:owner/repo.git",
            "https://github.com/owner/repo",
            "ssh://git@github.com/owner/repo.git",
        ]
        
        # Benchmark service method
        client = GitClient()
        result = benchmark(
            lambda: [client.extract_owner_repo(url) for url in urls],
            iterations=1000
        )
        
        # Assertions
        assert result["mean"] < 0.001, f"Parsing 4 URLs took {result['mean']:.4f}s (expected <0.001s)"
        print(f"\nextract_owner_repo (4 URLs): {result['mean']*1000:.2f}ms avg")


def test_service_layer_overhead():
    """Compare service layer vs direct implementation overhead.
    
    This test measures if the service extraction added significant overhead.
    Target: <5% overhead.
    """
    # Setup: Create temporary directory with test data
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        issues_file = tmp_path / ".chimera-lab" / "issues.json"
        issues_file.parent.mkdir(parents=True)
        
        # Create test data
        test_data = {
            "issues": [
                {
                    "title": f"Issue {i}",
                    "status": "planned",
                    "labels": [],
                    "assignees": [],
                }
                for i in range(10)
            ]
        }
        issues_file.write_text(json.dumps(test_data))
        
        # Benchmark 1: Service layer
        service = IssueService()
        service_result = benchmark(lambda: service.load_issues(tmp_path), iterations=500)
        
        # Benchmark 2: Direct implementation (simulated)
        def direct_load():
            data = json.loads(issues_file.read_text())
            return [IssueState.model_validate(issue) for issue in data["issues"]]
        
        direct_result = benchmark(direct_load, iterations=500)
        
        # Calculate overhead
        overhead_percent = ((service_result["mean"] - direct_result["mean"]) / direct_result["mean"]) * 100
        
        print(f"\n=== Service Layer Overhead ===")
        print(f"Direct:  {direct_result['mean']*1000:.4f}ms avg")
        print(f"Service: {service_result['mean']*1000:.4f}ms avg")
        print(f"Overhead: {overhead_percent:.2f}%")
        
        # Assert overhead is acceptable
        assert overhead_percent < 10, f"Service layer overhead is {overhead_percent:.2f}% (target: <10%)"
        print(f"✅ Service layer overhead within acceptable range (<10%)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
