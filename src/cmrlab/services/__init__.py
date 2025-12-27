"""Service layer for chimera-lab CLI.

This module provides service classes that encapsulate business logic
for repository operations, organization management, and git interactions.
Services are designed to be testable with dependency injection and
return typed models instead of raw dictionaries.
"""

from cmrlab.services.git_client import GitClient
from cmrlab.services.repository_service import RepositoryService
from cmrlab.services.org_service import OrgService

__all__ = [
    "GitClient",
    "RepositoryService",
    "OrgService",
]
