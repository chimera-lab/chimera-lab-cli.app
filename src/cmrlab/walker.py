from os import getcwd, path, chdir, getenv
from git import InvalidGitRepositoryError, Repo
from typing import List
from .types.repository import RepoModel

class Walker:
    """Go through the directory path looking for .chimera-lab super repository"""
    
    """Walker stop trigger"""
    dir: str = ".chimera-lab/"

    """Env variable name with the fallback path"""
    env: str = "CHIMERA_LAB_CLI_ORG_PATH"

    @staticmethod
    def get_repos(level: int = 1) -> List[RepoModel]:
        """Recursively iterates repositories
        Args:
            level (int): Starting level
        Returns:
            out (str): Path of the detected .chimera-lab super repository
        """
        
        """Root path of the organization"""
        org: Repo = Repo(Walker.get_org_path(level=level))
        
        """Root indexed by id"""
        repos_by_name = {}

        def recsearch(repo: Repo, parent: Repo|None = None, level: int = 0) -> List[RepoModel] : 
            """Current repository Name"""
            repo_name: str = str(repo.working_dir).split("/")[-1]
            """Current repository data"""
            repo_data: RepoModel = RepoModel(
                repo_name,
                "None",
                path = str(repo.working_dir),
                level = level
            )

            if repo_data.is_planned:
                return []
            
            """List of repos"""
            repos: List[RepoModel] = []
            """Depth level"""
            level += 1

            parent_name: str = str(parent.working_dir).split("/")[-1] if parent else ""

            repo_template = repo_name.split('.')[-1] if '.' in repo_name and len(repo_name.split('.')[-1]) > 0 else 'None'
            
            if repo_template == "template":
                repo_data.template = "repository.template"
                repo_data.is_template = True
            else:
                repo_data.template = repo_template+".template"
                repo_data.is_template = False

            repo_data.parent = parent_name

            if repo_name in repos_by_name:
                if level < repos_by_name[repo_name]['level']:
                    repos_by_name[repo_name]['level'] = level 
            else:
                repos_by_name[repo_name] = repo_data

            repos.append(repo_data)

            for submodule in repo.submodules:
                    try:
                        subrepo = Repo(str(repo.working_dir)+"/"+str(submodule.path))
                    except InvalidGitRepositoryError:
                        # print("[red]InvalidGitRepositoryError[/red]"+repo.working_dir+"/"+submodule.path)
                        continue
                    else:
                        repos.extend(recsearch(subrepo, repo, level))
            return repos

        repos = recsearch(org)

        return repos

    @staticmethod
    def get_repo_path(level: int = 1) -> str :
        """Iterates over the path until a chimera-lab repository is found
        Args:
            level (int): Starting level
        Returns:
            out (str): Path of the detected .chimera-lab super repository
        """
        out: str = ""
        while( out == "" and getcwd() != "/"):
            if level and path.exists(Walker.dir):
                out = getcwd()
                level -= 1
            chdir('..')
        if not out and Walker.env:
            out = str(getenv(Walker.env))
        return out

    @staticmethod
    def get_org_path(level: int = 1) -> str :
        """Iterates over the path until a chimera-lab organization is found
        If not found an environment variable value will be used 
        Args:
            level (int): Starting level
        Returns:
            out (str): Path of the detected .chimera-lab super repository
        """
        out: str = ""
        while( out == "" and getcwd() != "/"):
            if level and path.exists(Walker.dir) and getcwd().split('.')[-1] == "org":
                out = getcwd()
                level -= 1
            chdir('..')
        if not out and Walker.env:
            out = str(getenv(Walker.env))
        return out
