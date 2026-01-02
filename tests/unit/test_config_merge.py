"""Unit tests for hierarchical config merge logic.

Tests the merging of org-wide configs with repo-specific configs,
including validation of group references.
"""

import pytest
from pathlib import Path
from cmrlab.types.config import (
    OrgWideLabels,
    OrgWideMilestones,
    OrgWideIssues,
    HierarchicalRepoConfig,
    MergedRepoConfig,
    RepoOrgReferences,
    RepoSpecificItems,
)


class TestOrgWideConfigs:
    """Test loading and validation of org-wide configs."""
    
    def test_org_wide_labels_empty(self):
        """Test empty org-wide labels."""
        labels = OrgWideLabels(groups={})
        assert labels.groups == {}
    
    def test_org_wide_labels_with_groups(self):
        """Test org-wide labels with multiple groups."""
        labels = OrgWideLabels(groups={
            "default": [
                {"name": "bug", "color": "d73a4a", "description": "Bug"},
                {"name": "enhancement", "color": "a2eeef", "description": "Enhancement"},
            ],
            "app": [
                {"name": "ui", "color": "1d76db", "description": "UI"},
            ],
        })
        
        assert "default" in labels.groups
        assert "app" in labels.groups
        assert len(labels.groups["default"]) == 2
        assert len(labels.groups["app"]) == 1
    
    def test_org_wide_milestones_with_groups(self):
        """Test org-wide milestones with groups."""
        milestones = OrgWideMilestones(groups={
            "default": [
                {"title": "v1.0", "description": "First release"},
            ],
        })
        
        assert "default" in milestones.groups
        assert len(milestones.groups["default"]) == 1
    
    def test_org_wide_issues_with_groups(self):
        """Test org-wide issues with groups."""
        issues = OrgWideIssues(groups={
            "default": [
                {"title": "Setup repo", "labels": ["documentation"]},
            ],
        })
        
        assert "default" in issues.groups
        assert len(issues.groups["default"]) == 1


class TestHierarchicalRepoConfig:
    """Test repository hierarchical configuration."""
    
    def test_empty_hierarchical_config(self):
        """Test empty hierarchical config."""
        config = HierarchicalRepoConfig()
        
        assert config.org.labels == []
        assert config.org.milestones == []
        assert config.org.issues == []
        assert config.repo.labels == []
        assert config.repo.milestones == []
        assert config.repo.issues == []
    
    def test_hierarchical_config_with_org_refs(self):
        """Test hierarchical config with org references."""
        config = HierarchicalRepoConfig(
            org=RepoOrgReferences(
                labels=["default", "app"],
                milestones=["default"],
                issues=[],
            )
        )
        
        assert "default" in config.org.labels
        assert "app" in config.org.labels
        assert "default" in config.org.milestones
    
    def test_hierarchical_config_with_repo_items(self):
        """Test hierarchical config with repo-specific items."""
        config = HierarchicalRepoConfig(
            repo=RepoSpecificItems(
                labels=[{"name": "custom", "color": "ff0000"}],
                milestones=[],
                issues=[],
            )
        )
        
        assert len(config.repo.labels) == 1
        assert config.repo.labels[0]["name"] == "custom"


class TestMergeLogic:
    """Test configuration merging logic."""
    
    def test_merge_org_only(self):
        """Test merge with only org groups (no repo items)."""
        org_labels = OrgWideLabels(groups={
            "default": [
                {"name": "bug", "color": "d73a4a"},
                {"name": "enhancement", "color": "a2eeef"},
            ],
        })
        org_milestones = OrgWideMilestones(groups={})
        org_issues = OrgWideIssues(groups={})
        
        repo_config = HierarchicalRepoConfig(
            org=RepoOrgReferences(labels=["default"]),
        )
        
        merged = MergedRepoConfig.from_hierarchical(
            repo_config=repo_config,
            org_labels=org_labels,
            org_milestones=org_milestones,
            org_issues=org_issues,
        )
        
        assert len(merged.labels) == 2
        assert merged.labels[0]["name"] == "bug"
        assert merged.labels[1]["name"] == "enhancement"
        assert len(merged.milestones) == 0
        assert len(merged.issues) == 0
    
    def test_merge_repo_only(self):
        """Test merge with only repo-specific items (no org refs)."""
        org_labels = OrgWideLabels(groups={})
        org_milestones = OrgWideMilestones(groups={})
        org_issues = OrgWideIssues(groups={})
        
        repo_config = HierarchicalRepoConfig(
            repo=RepoSpecificItems(
                labels=[{"name": "custom", "color": "ff0000"}],
            ),
        )
        
        merged = MergedRepoConfig.from_hierarchical(
            repo_config=repo_config,
            org_labels=org_labels,
            org_milestones=org_milestones,
            org_issues=org_issues,
        )
        
        assert len(merged.labels) == 1
        assert merged.labels[0]["name"] == "custom"
    
    def test_merge_org_and_repo(self):
        """Test merge combining org groups and repo items."""
        org_labels = OrgWideLabels(groups={
            "default": [
                {"name": "bug", "color": "d73a4a"},
            ],
            "app": [
                {"name": "ui", "color": "1d76db"},
            ],
        })
        org_milestones = OrgWideMilestones(groups={})
        org_issues = OrgWideIssues(groups={})
        
        repo_config = HierarchicalRepoConfig(
            org=RepoOrgReferences(labels=["default", "app"]),
            repo=RepoSpecificItems(
                labels=[{"name": "custom", "color": "ff0000"}],
            ),
        )
        
        merged = MergedRepoConfig.from_hierarchical(
            repo_config=repo_config,
            org_labels=org_labels,
            org_milestones=org_milestones,
            org_issues=org_issues,
        )
        
        assert len(merged.labels) == 3
        assert merged.labels[0]["name"] == "bug"  # from default
        assert merged.labels[1]["name"] == "ui"   # from app
        assert merged.labels[2]["name"] == "custom"  # from repo
    
    def test_merge_invalid_group_reference(self):
        """Test merge fails when referencing non-existent org group."""
        org_labels = OrgWideLabels(groups={
            "default": [{"name": "bug", "color": "d73a4a"}],
        })
        org_milestones = OrgWideMilestones(groups={})
        org_issues = OrgWideIssues(groups={})
        
        repo_config = HierarchicalRepoConfig(
            org=RepoOrgReferences(labels=["default", "nonexistent"]),
        )
        
        with pytest.raises(ValueError, match="Label group 'nonexistent' referenced but not found"):
            MergedRepoConfig.from_hierarchical(
                repo_config=repo_config,
                org_labels=org_labels,
                org_milestones=org_milestones,
                org_issues=org_issues,
            )
    
    def test_merge_multiple_groups(self):
        """Test merge with multiple org groups for different types."""
        org_labels = OrgWideLabels(groups={
            "default": [{"name": "bug", "color": "d73a4a"}],
            "app": [{"name": "ui", "color": "1d76db"}],
        })
        org_milestones = OrgWideMilestones(groups={
            "default": [{"title": "v1.0", "description": "Release"}],
        })
        org_issues = OrgWideIssues(groups={
            "default": [{"title": "Setup", "labels": ["docs"]}],
        })
        
        repo_config = HierarchicalRepoConfig(
            org=RepoOrgReferences(
                labels=["default", "app"],
                milestones=["default"],
                issues=["default"],
            ),
        )
        
        merged = MergedRepoConfig.from_hierarchical(
            repo_config=repo_config,
            org_labels=org_labels,
            org_milestones=org_milestones,
            org_issues=org_issues,
        )
        
        assert len(merged.labels) == 2
        assert len(merged.milestones) == 1
        assert len(merged.issues) == 1
    
    def test_merge_preserves_order(self):
        """Test that merge preserves order (org groups first, then repo items)."""
        org_labels = OrgWideLabels(groups={
            "group1": [{"name": "label1", "color": "111111"}],
            "group2": [{"name": "label2", "color": "222222"}],
        })
        org_milestones = OrgWideMilestones(groups={})
        org_issues = OrgWideIssues(groups={})
        
        repo_config = HierarchicalRepoConfig(
            org=RepoOrgReferences(labels=["group1", "group2"]),
            repo=RepoSpecificItems(
                labels=[{"name": "label3", "color": "333333"}],
            ),
        )
        
        merged = MergedRepoConfig.from_hierarchical(
            repo_config=repo_config,
            org_labels=org_labels,
            org_milestones=org_milestones,
            org_issues=org_issues,
        )
        
        # Order should be: group1 items, group2 items, repo items
        assert merged.labels[0]["name"] == "label1"
        assert merged.labels[1]["name"] == "label2"
        assert merged.labels[2]["name"] == "label3"


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_empty_group_in_org_config(self):
        """Test handling of empty group in org config."""
        org_labels = OrgWideLabels(groups={
            "default": [],
        })
        org_milestones = OrgWideMilestones(groups={})
        org_issues = OrgWideIssues(groups={})
        
        repo_config = HierarchicalRepoConfig(
            org=RepoOrgReferences(labels=["default"]),
        )
        
        merged = MergedRepoConfig.from_hierarchical(
            repo_config=repo_config,
            org_labels=org_labels,
            org_milestones=org_milestones,
            org_issues=org_issues,
        )
        
        assert len(merged.labels) == 0
    
    def test_duplicate_references_same_group(self):
        """Test referencing same group multiple times."""
        org_labels = OrgWideLabels(groups={
            "default": [{"name": "bug", "color": "d73a4a"}],
        })
        org_milestones = OrgWideMilestones(groups={})
        org_issues = OrgWideIssues(groups={})
        
        repo_config = HierarchicalRepoConfig(
            org=RepoOrgReferences(labels=["default", "default"]),
        )
        
        merged = MergedRepoConfig.from_hierarchical(
            repo_config=repo_config,
            org_labels=org_labels,
            org_milestones=org_milestones,
            org_issues=org_issues,
        )
        
        # Should include items twice
        assert len(merged.labels) == 2
