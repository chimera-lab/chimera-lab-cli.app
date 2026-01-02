"""Service registry for dependency injection.

Provides centralized access to services with factory methods and
singleton behavior where appropriate. This ensures consistent service
instantiation and lifecycle management across the CLI.
"""

from typing import Optional
from pathlib import Path

from cmrlab.services.config_service import ConfigService
from cmrlab.services.org_service import OrgService
from cmrlab.services.repository_service import RepositoryService
from cmrlab.services.knowledge_service import KnowledgeService
from cmrlab.services.issue_service import IssueService
from cmrlab.services.milestone_service import MilestoneService
from cmrlab.services.label_service import LabelService


class ServiceRegistry:
    """Central registry for service instances.
    
    Provides factory methods for creating and accessing services.
    Implements singleton pattern for stateless services.
    
    Usage:
        registry = ServiceRegistry()
        config_service = registry.get_config_service()
        org_service = registry.get_org_service(config_service)
    """
    
    def __init__(self):
        """Initialize ServiceRegistry with empty singleton cache."""
        self._config_service: Optional[ConfigService] = None
        self._knowledge_service: Optional[KnowledgeService] = None
        self._issue_service: Optional[IssueService] = None
        self._milestone_service: Optional[MilestoneService] = None
        self._label_service: Optional[LabelService] = None
    
    def get_config_service(self) -> ConfigService:
        """Get ConfigService instance (singleton).
        
        Returns:
            ConfigService instance
        """
        if self._config_service is None:
            self._config_service = ConfigService()
        return self._config_service
    
    def get_org_service(self, config_service: Optional[ConfigService] = None) -> OrgService:
        """Get OrgService instance with optional ConfigService dependency.
        
        Args:
            config_service: Optional ConfigService instance. If not provided,
                          will use the registry's singleton ConfigService.
        
        Returns:
            OrgService instance
        """
        if config_service is None:
            config_service = self.get_config_service()
        return OrgService(config_service=config_service)
    
    def get_repository_service(self, repo_path: Path) -> RepositoryService:
        """Get RepositoryService instance for a specific repository.
        
        Args:
            repo_path: Path to the repository
        
        Returns:
            RepositoryService instance
        """
        return RepositoryService(repo_path)
    
    def get_knowledge_service(self) -> KnowledgeService:
        """Get KnowledgeService instance (singleton).
        
        Returns:
            KnowledgeService instance
        """
        if self._knowledge_service is None:
            self._knowledge_service = KnowledgeService()
        return self._knowledge_service
    
    def get_issue_service(self) -> IssueService:
        """Get IssueService instance (singleton).
        
        Returns:
            IssueService instance
        """
        if self._issue_service is None:
            self._issue_service = IssueService()
        return self._issue_service
    
    def get_milestone_service(self) -> MilestoneService:
        """Get MilestoneService instance (singleton).
        
        Returns:
            MilestoneService instance
        """
        if self._milestone_service is None:
            self._milestone_service = MilestoneService()
        return self._milestone_service
    
    def get_label_service(self) -> LabelService:
        """Get LabelService instance (singleton).
        
        Returns:
            LabelService instance
        """
        if self._label_service is None:
            self._label_service = LabelService()
        return self._label_service
    
    def reset(self) -> None:
        """Reset all singleton instances.
        
        Useful for testing. After calling this, next get_*_service()
        calls will create fresh instances.
        """
        self._config_service = None
        self._knowledge_service = None
        self._issue_service = None
        self._milestone_service = None
        self._label_service = None


# Global singleton instance
_global_registry: Optional[ServiceRegistry] = None


def get_registry() -> ServiceRegistry:
    """Get or create the global ServiceRegistry instance.
    
    Returns:
        Global ServiceRegistry singleton
    """
    global _global_registry
    if _global_registry is None:
        _global_registry = ServiceRegistry()
    return _global_registry


def reset_registry() -> None:
    """Reset the global ServiceRegistry instance.
    
    Useful for testing. After calling this, next get_registry() call
    will create a fresh instance.
    """
    global _global_registry
    if _global_registry is not None:
        _global_registry.reset()
    _global_registry = None
