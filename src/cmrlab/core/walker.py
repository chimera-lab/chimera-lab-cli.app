from os import getcwd, path, getenv
from pathlib import Path
from typing import List, Optional

from git import InvalidGitRepositoryError, Repo

from cmrlab.types.repository import RepoModel

class Walker:
    """Go through the directory path looking for .chimera-lab super repository"""
    
    """Walker stop trigger"""
    dir: str = ".chimera-lab/"

    """Env variable name with the fallback path"""
    env: str = "CHIMERA_LAB_CLI_ORG_PATH"

    @staticmethod
    def get_repos(level: int = 1) -> List[RepoModel]:
        """Recursively iterates repositories.
        
        Args:
            level (int): Starting level (unused, kept for compatibility)
        
        Returns:
            List[RepoModel]: List of discovered repositories
        """
        org_path = Walker.get_repo_path()
        if not org_path:
            return []
        
        """Root indexed by name"""
        repos_by_name = {}

        def recsearch(repo: Repo, parent: Optional[Repo] = None, level: int = 0) -> List[RepoModel]:
            """Current repository Name"""
            repo_name: str = str(repo.working_dir).split("/")[-1]
            
            """Resolve template type from repo name"""
            repo_template = repo_name.split('.')[-1] if '.' in repo_name and len(repo_name.split('.')[-1]) > 0 else 'None'
            if repo_template == "template":
                template_type = "repository.template"
                is_template_flag = True
            else:
                template_type = repo_template+".template"
                is_template_flag = False
            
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
                except InvalidGitRepositoryError:
                    continue
                else:
                    repos.extend(recsearch(subrepo, repo, level))
            return repos

        try:
            org = Repo(org_path)
            repos = recsearch(org)
            return repos
        except Exception:
            return []

    @staticmethod
    def get_repo_path(level: int = 1) -> str:
        """Iterates over the path until a chimera-lab repository is found.
        
        Args:
            level (int): Starting level
        
        Returns:
            str: Path of the detected .chimera-lab super repository
        """
        current = Path(getcwd())
        levels_checked = 0
        
        while levels_checked < level + 10:  # Prevent infinite loops
            if (current / Walker.dir).exists():
                return str(current)
            if current == current.parent:
                break
            current = current.parent
            levels_checked += 1
        
        if Walker.env:
            env_path = getenv(Walker.env)
            if env_path:
                return str(env_path)
        
        return ""

    @staticmethod
    def get_org_path(level: int = 1) -> str:
        """Iterates over the path until a chimera-lab organization is found.
        If not found, an environment variable value will be used.
        
        Args:
            level (int): Starting level
        
        Returns:
            str: Path of the detected .chimera-lab super repository
        """
        current = Path(getcwd())
        levels_checked = 0
        
        while levels_checked < level + 10:  # Prevent infinite loops
            if (current / Walker.dir).exists() and current.name.endswith(".org"):
                return str(current)
            if current == current.parent:
                break
            current = current.parent
            levels_checked += 1
        
        if Walker.env:
            env_path = getenv(Walker.env)
            if env_path:
                return str(env_path)
        
        return ""
