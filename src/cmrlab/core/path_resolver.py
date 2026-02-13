"""Path resolution utilities for chimera-lab CLI.

Provides centralized path discovery for organization and repository roots.
"""

from os import getcwd, getenv
from pathlib import Path
from typing import List, Optional

from git import InvalidGitRepositoryError, Repo

from cmrlab.core.constants import get_template_info
from cmrlab.types.repository import RepoModel


class PathResolver:
    """Resolves paths to chimera-lab organization and repository roots.
    
    This class provides static methods for discovering:
    - Organization root (directory ending with .org containing .chimera-lab/)
    - Repository root (any directory containing .chimera-lab/)
    - Repository listings through git submodule traversal
    
    Includes caching to avoid redundant filesystem traversals.
    """
    
    # Class-level cache for discovered paths
    _org_path_cache: Optional[Path] = None
    # Note: _repo_path_cache removed - repo path now always searches from CWD
    
    """PathResolver stop trigger"""
    dir: str = ".chimera-lab/"

    """Env variable name with the fallback path"""
    env: str = "CHIMERA_LAB_CLI_ORG_PATH"

    @classmethod
    def clear_cache(cls) -> None:
        """Clear cached paths. Useful for testing or when filesystem changes.
        
        Note: Only clears org_path cache. Repo path is always searched from CWD.
        """
        cls._org_path_cache = None

    @staticmethod
    def get_repos() -> List[RepoModel]:
        """Recursively iterates repositories through git submodules.
        
        Returns:
            List[RepoModel]: List of discovered repositories
        """
        org_path = PathResolver.get_org_path()
        if not org_path:
            return []
        
        """Root indexed by name"""
        repos_by_name = {}

        def recsearch(repo: Repo, parent: Optional[Repo] = None, level: int = 0) -> List[RepoModel]:
            """Current repository Name"""
            repo_name: str = str(repo.working_dir).split("/")[-1]
            
            """Resolve template type from repo name using centralized constants"""
            template_type, is_template_flag = get_template_info(repo_name)
            
            if template_type is None:
                template_type = "None"
            
            """Parent repository name"""
            parent_name: str = str(parent.working_dir).split("/")[-1] if parent else ""
            
            """Create repository data using Pydantic constructor"""
            repo_data: RepoModel = RepoModel(
                name=repo_name,
                parent=parent_name,
                template=template_type,
                path=str(repo.working_dir),
                level=level,
                is_template=is_template_flag,
                is_planned=False
            )

            if repo_data.is_planned:
                return []
            
            """List of repos"""
            repos: List[RepoModel] = []
            """Depth level"""
            level += 1

            if repo_name in repos_by_name:
                if level < repos_by_name[repo_name].level:
                    repos_by_name[repo_name] = repo_data
            else:
                repos_by_name[repo_name] = repo_data

            repos.append(repo_data)

            for submodule in repo.submodules:
                try:
                    subrepo = Repo(str(repo.working_dir)+"/"+str(submodule.path))
                except (InvalidGitRepositoryError, Exception):
                    # Skip invalid git repos or any other errors
                    continue
                else:
                    repos.extend(recsearch(subrepo, repo, level))
            return repos

        try:
            org = Repo(str(org_path))
            repos = recsearch(org)
            return repos
        except Exception as e:
            # Log error for debugging but return empty list
            import sys
            print(f"Warning: Failed to discover repos: {e}", file=sys.stderr)
            return []

    @classmethod
    def get_repo_path(cls, level: int = 1) -> Optional[Path]:
        """Find repository root by looking for .chimera-lab/ directory.
        
        Iterates upward from current directory until a .chimera-lab/ directory
        is found. Searches all the way up to filesystem root without artificial
        limits. Does NOT cache result to ensure fresh detection when CWD changes.
        
        Returns:
            Path to repository root or None if not found
        """
        # DO NOT use cache - always search from current directory
        # This ensures we find the closest .chimera-lab when CWD changes
        
        current = Path(getcwd()).resolve()
        
        # Search upward until we find .chimera-lab or reach filesystem root
        while True:
            if (current / cls.dir).exists():
                return current
            
            # Reached filesystem root
            if current == current.parent:
                break
            
            current = current.parent
        
        # Not found in directory tree, try environment variable as fallback
        if cls.env:
            env_path = getenv(cls.env)
            if env_path:
                path_obj = Path(env_path).resolve()
                if path_obj.exists() and (path_obj / cls.dir).exists():
                    return path_obj
        
        return None
    
    @staticmethod
    def find_repo_root(start_path: Optional[Path] = None) -> Optional[Path]:
        """Find repository root by looking for .git directory.
        
        Searches upward from start_path (defaults to cwd) for a .git directory,
        which indicates the root of a git repository.
        
        Args:
            start_path: Starting directory for search (defaults to Path.cwd())
            
        Returns:
            Repository root path or None if not found
        """
        current = start_path or Path(getcwd())
        
        # Check current directory and all parents
        for parent in [current] + list(current.parents):
            git_dir = parent / ".git"
            if git_dir.exists():
                return parent
        
        return None
    
    @staticmethod
    def get_org_dir(subdir: str, start_path: Optional[Path] = None) -> Optional[Path]:
        """Get organization document directory.
        
        Args:
            subdir: Subdirectory path under .chimera-lab (e.g., "agents", "prompts")
            start_path: Starting directory for org root search
            
        Returns:
            Path to org directory or None if not found
            
        Example:
            >>> PathResolver.get_org_dir("agents")
            Path("/org/root/.chimera-lab/agents")
        """
        org_root = PathResolver.find_org_root(start_path)
        if not org_root:
            return None
        
        target_dir = org_root / ".chimera-lab" / subdir
        return target_dir if target_dir.exists() else None
    
    @staticmethod
    def get_repo_dir(
        subdir: str,
        create: bool = False,
        start_path: Optional[Path] = None
    ) -> Optional[Path]:
        """Get repository document directory.
        
        Args:
            subdir: Subdirectory path under repo root (e.g., ".github/agents", "docs/knowledge")
            create: Create directory if it doesn't exist
            start_path: Starting directory for repo root search
            
        Returns:
            Path to repo directory or None if not found and create=False
            
        Example:
            >>> PathResolver.get_repo_dir(".github/agents", create=True)
            Path("/repo/root/.github/agents")
        """
        # Use get_repo_path() instead of find_repo_root() for consistency
        repo_root = PathResolver.get_repo_path() if start_path is None else PathResolver.find_repo_root(start_path)
        if not repo_root:
            return None
        
        target_dir = repo_root / subdir
        
        if create and not target_dir.exists():
            target_dir.mkdir(parents=True, exist_ok=True)
        
        return target_dir if target_dir.exists() or create else None
    
    @staticmethod
    def get_org_skills_dir(start_path: Optional[Path] = None) -> Optional[Path]:
        """Get organization skills directory.
        
        Convenience method for getting org-level skills directory at
        {org_root}/.chimera-lab/skills/
        
        Args:
            start_path: Starting directory for org root search
            
        Returns:
            Path to org skills directory or None if not found
            
        Example:
            >>> PathResolver.get_org_skills_dir()
            Path("/org/root/.chimera-lab/skills")
        """
        return PathResolver.get_org_dir("skills", start_path)
    
    @staticmethod
    def get_repo_skills_dir(
        create: bool = False,
        start_path: Optional[Path] = None
    ) -> Optional[Path]:
        """Get repository skills directory.
        
        Convenience method for getting repo-level skills directory at
        {repo_root}/.github/skills/
        
        Args:
            create: Create directory if it doesn't exist
            start_path: Starting directory for repo root search
            
        Returns:
            Path to repo skills directory or None if not found and create=False
            
        Example:
            >>> PathResolver.get_repo_skills_dir(create=True)
            Path("/repo/root/.github/skills")
        """
        return PathResolver.get_repo_dir(".github/skills", create=create, start_path=start_path)

    @classmethod
    def get_org_path(cls, level: int = 1) -> Optional[Path]:
        """Find organization root by looking for .org directory with .chimera-lab/.
        
        Iterates upward from current directory until a directory ending with
        '.org' containing .chimera-lab/ is found. Falls back to environment variable.
        Results are cached for performance.
        
        Args:
            level (int): Starting level (used for compatibility, prefer default)
        
        Returns:
            Path to organization root or None if not found
        """
        # Return cached value if available
        if cls._org_path_cache is not None:
            return cls._org_path_cache
        
        current = Path(getcwd())
        levels_checked = 0
        
        while levels_checked < level + 10:  # Prevent infinite loops
            chimera_lab_dir = current / cls.dir
            
            if chimera_lab_dir.exists():
                # Check for .org suffix
                if current.name.endswith(".org"):
                    cls._org_path_cache = current
                    return current
                
                # Check for config/ subdirectory (new standard)
                # BUT: Must have .org suffix or be root-level organization
                if (chimera_lab_dir / "config").exists() and current.name.endswith(".org"):
                    cls._org_path_cache = current
                    return current
            
            if current == current.parent:
                break
            current = current.parent
            levels_checked += 1
        
        # Fallback to environment variable
        if cls.env:
            env_path = getenv(cls.env)
            if env_path:
                path_obj = Path(env_path)
                if path_obj.exists():
                    cls._org_path_cache = path_obj
                    return path_obj
        
        return None
    
    @classmethod
    def require_org_path(cls) -> Path:
        """Get organization path or raise PathNotFoundError.
        
        Convenience method that guarantees a valid Path object or raises
        an exception with a clear error message.
        
        Returns:
            Path to organization root
            
        Raises:
            PathNotFoundError: If organization root cannot be found
        """
        org_path = cls.get_org_path()
        if org_path is None:
            # Import here to avoid circular dependency
            from cmrlab.exceptions import PathNotFoundError
            raise PathNotFoundError(
                "Unable to locate organization root. "
                "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization "
                "(directory ending with .org containing .chimera-lab/)."
            )
        return org_path
    
    @classmethod
    def require_repo_path(cls) -> Path:
        """Get repository path or raise PathNotFoundError.
        
        Convenience method that guarantees a valid Path object or raises
        an exception with a clear error message.
        
        Returns:
            Path to repository root
            
        Raises:
            PathNotFoundError: If repository root cannot be found
        """
        repo_path = cls.get_repo_path()
        if repo_path is None:
            # Import here to avoid circular dependency
            from cmrlab.exceptions import PathNotFoundError
            raise PathNotFoundError(
                "Unable to locate repository root. "
                "Run from within a chimera-lab repository "
                "(directory containing .chimera-lab/)."
            )
        return repo_path
    
    @staticmethod
    def find_org_root(start_path: Optional[Path] = None) -> Optional[Path]:
        """Find organization root by navigating up directory hierarchy.
        
        Searches for the root organization directory by looking for:
        1. Directory ending with '.org' that contains .chimera-lab/
        2. Directory containing .chimera-lab/ with settings.json or meta.json
        3. Falls back to CHIMERA_LAB_CLI_ORG_PATH environment variable
        
        Note: This is a non-caching variant. Prefer get_org_path() for
        better performance in repeated calls.
        
        Args:
            start_path: Starting path for search (defaults to current directory)
        
        Returns:
            Path to organization root or None if not found
        
        Examples:
            >>> PathResolver.find_org_root()
            Path('/home/user/chimera-lab.org')
            
            >>> PathResolver.find_org_root(Path('/home/user/chimera-lab.org/my-repo.app'))
            Path('/home/user/chimera-lab.org')
        """
        current = start_path or Path(getcwd())
        levels_checked = 0
        max_levels = 20
        
        while levels_checked < max_levels:
            chimera_lab_dir = current / PathResolver.dir
            
            # Check if directory has .chimera-lab/
            if chimera_lab_dir.exists():
                # Check for settings.json or meta.json (organization indicators)
                settings_file = chimera_lab_dir / "settings.json"
                meta_file = chimera_lab_dir / "meta.json"
                
                if settings_file.exists() or meta_file.exists():
                    return current
                
                # Also check for .org suffix (backward compatibility)
                if current.name.endswith(".org"):
                    return current
            
            # Stop at filesystem root
            if current == current.parent:
                break
            
            current = current.parent
            levels_checked += 1
        
        # Fallback to environment variable
        if PathResolver.env:
            env_path = getenv(PathResolver.env)
            if env_path:
                env_path_obj = Path(env_path)
                if env_path_obj.exists():
                    return env_path_obj
        
        return None
