"""Organization service for managing chimera-lab organization operations.

Encapsulates business logic for organization-level operations like
repository listing, filtering, and statistics. Delegates to Walker
for repository discovery.
"""

from pathlib import Path
from typing import List, Dict, Optional, Any
from collections import Counter

from cmrlab.core.path_resolver import PathResolver, Walker
from cmrlab.types.repository import RepoModel
from cmrlab.types.service_models import OrgStatsResult
from cmrlab.utils.console import filter_repos_by_pattern


class OrgService:
    """Service for organization-level operations.
    
    Handles repository discovery, filtering, and statistics.
    Wraps Walker functionality with typed interfaces.
    """
    
    def __init__(self):
        """Initialize OrgService."""
        pass
    
    # ========================================================================
    # Repository Discovery
    # ========================================================================
    
    def get_org_path(self) -> Optional[str]:
        """Get organization path from Walker.
        
        Returns:
            Organization path or None if not found
        """
        return Walker.get_org_path()
    
    def get_all_repos(self) -> List[RepoModel]:
        """Get all repositories in the organization.
        
        Returns:
            List of RepoModel instances
        """
        return Walker.get_repos()
    
    def get_repos_by_filter(self, pattern: Optional[str] = None) -> List[RepoModel]:
        """Get repositories filtered by pattern.
        
        Args:
            pattern: Filter pattern (suffix like .topic or glob like cli*)
            
        Returns:
            List of filtered RepoModel instances
        """
        repos = self.get_all_repos()
        if pattern:
            repos = filter_repos_by_pattern(repos, pattern)
        return repos
    
    def get_topic_repos(self) -> List[RepoModel]:
        """Get all topic repositories (.topic suffix).
        
        Returns:
            List of topic RepoModel instances
        """
        repos = self.get_all_repos()
        return [r for r in repos if r.name.endswith(".topic")]
    
    def get_repos_by_template(self, template: str) -> List[RepoModel]:
        """Get repositories using a specific template.
        
        Args:
            template: Template name (e.g., "topic.template")
            
        Returns:
            List of matching RepoModel instances
        """
        repos = self.get_all_repos()
        return [r for r in repos if r.template == template]
    
    def get_template_repos(self) -> List[RepoModel]:
        """Get all template repositories.
        
        Returns:
            List of template RepoModel instances
        """
        repos = self.get_all_repos()
        return [r for r in repos if r.is_template]
    
    # ========================================================================
    # Statistics
    # ========================================================================
    
    def get_org_stats(self) -> OrgStatsResult:
        """Get statistics about the organization's repositories.
        
        Returns:
            OrgStatsResult with aggregated metrics
        """
        repos = self.get_all_repos()
        
        # Count by template
        by_template: Dict[str, int] = {}
        for repo in repos:
            template = repo.template or "unknown"
            by_template[template] = by_template.get(template, 0) + 1
        
        # Count by level
        by_level: Dict[int, int] = {}
        for repo in repos:
            by_level[repo.level] = by_level.get(repo.level, 0) + 1
        
        # Count special types
        template_count = sum(1 for r in repos if r.is_template)
        planned_count = sum(1 for r in repos if r.is_planned)
        
        return OrgStatsResult(
            total_repos=len(repos),
            by_template=by_template,
            by_level=by_level,
            template_repos=template_count,
            planned_repos=planned_count
        )
    
    # ========================================================================
    # Metadata Operations
    # ========================================================================
    
    def load_repo_metadata(self, repo_path: Path) -> Optional[Dict[str, Any]]:
        """Load metadata from .chimera-lab/meta.json if it exists.
        
        Args:
            repo_path: Path to the repository
            
        Returns:
            Dictionary with metadata or None if not found
        """
        import json
        
        meta_file = repo_path / ".chimera-lab" / "meta.json"
        if not meta_file.exists():
            return None
        try:
            return json.loads(meta_file.read_text(encoding="utf-8"))
        except Exception:
            return None
    
    # ========================================================================
    # Sorting and Organization
    # ========================================================================
    
    def sort_repos_by_hierarchy(self, repos: List[RepoModel]) -> List[RepoModel]:
        """Sort repositories by hierarchy level and name.
        
        Args:
            repos: List of repositories to sort
            
        Returns:
            Sorted list of repositories
        """
        return sorted(repos, key=lambda r: (r.level, r.name))
    
    def group_repos_by_parent(self, repos: List[RepoModel]) -> Dict[str, List[RepoModel]]:
        """Group repositories by their parent.
        
        Args:
            repos: List of repositories to group
            
        Returns:
            Dictionary mapping parent names to child repositories
        """
        groups: Dict[str, List[RepoModel]] = {}
        for repo in repos:
            parent = repo.parent or "root"
            if parent not in groups:
                groups[parent] = []
            groups[parent].append(repo)
        return groups
