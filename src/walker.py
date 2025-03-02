from os import getcwd, path, chdir, getenv
from typing import Optional

from git import InvalidGitRepositoryError, Repo

class Walker:
    """Go through the directory path looking for .chimera-lab super repository
    """
    
    """Walker stop trigger
    """
    dir = ".chimera-lab/"

    """Env variable name with the fallback path
    """
    env = "CHIMERA_LAB_CLI_ORG_PATH"

    """Env variable name with the fallback path
    """
    config = "./config/repos"

    def path(level: int = 1) -> str :
        """Iterates over the path until a .chimera-lab super reposity is founf
        If not found an environment variable value will be used 
        Args:
            level (int): Starting level
        Returns:
            out (str): Path of the detected .chimera-lab super repository
        """
        out = ""
        while( out == "" and getcwd() != "/"):
            if level and path.exists(Walker.dir):
                out = getcwd()
                level -= 1
            chdir('..')
        if not out and Walker.env:
            out = getenv(Walker.env)
        return out

    def repos(level: int = 1, planned: list = []) -> str :
        """Recursively iterates repositories
        Args:
            level (int): Starting level
        Returns:
            out (str): Path of the detected .chimera-lab super repository
        """
        org = Repo(Walker.path(level=level))
        ids = ['']

        def recsearch(repo: Repo, parent: Repo|None = None, level: int = 0):
            repos = []
            level += 1

            repo_name = repo.working_dir.split("/")[-1]
            parent_name = parent.working_dir.split("/")[-1] if parent else parent

            if repo_name in ids:
                repo_id = ids.index(repo_name)
            else:
                ids.append(repo_name)
                repo_id = ids.index(repo_name)

            repo_data = {
                "id" : repo_id,
                "name" : repo_name,
                "size" : 1000*level,
                "template" : "None",
                "path" : repo.working_dir,
                "level" : level
            }

            if parent_name is None:
                repos.extend([repo_data])
            else:
                if parent_name in ids:
                    parent_id = ids.index(parent_name)
                else:
                    ids.append(parent_name)
                    parent_id = ids.index(parent_name)

                repo_data["template"] = repo_name.split('.')[-1] if '.' in repo_name and len(repo_name.split('.')[-1]) > 0 else 'None'
                repo_data["parent_id"] = parent_id
                repo_data["parent"] = parent_name

                repos.extend([repo_data])

            for submodule in repo.submodules:
                try:
                    subrepo = Repo(repo.working_dir+"/"+submodule.path)
                except InvalidGitRepositoryError:
                    print("[red]InvalidGitRepositoryError[/red]"+repo.working_dir+"/"+submodule.path)
                    continue
                else:
                    repos.extend(recsearch(subrepo, repo, level))
            return repos

        return recsearch(org)
