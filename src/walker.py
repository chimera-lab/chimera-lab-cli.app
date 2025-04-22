from os import getcwd, path, chdir, getenv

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

    def repos(level: int = 1, planned: list = [], ignored: list = []) -> str :
        """Recursively iterates repositories
        Args:
            level (int): Starting level
        Returns:
            out (str): Path of the detected .chimera-lab super repository
        """
        """Root path of the organization"""
        org = Repo(Walker.path(level=level))
        """Root indexed by id"""
        repos_by_name = {}

        def recsearch(repo: Repo, parent: Repo|None = None, level: int = 0) -> list : 
            repo_name = repo.working_dir.split("/")[-1]
            if repo_name in ignored:
                return []
            
            """Holds the returning repos"""
            repos = []
            level += 1

            parent_name = parent.working_dir.split("/")[-1] if parent else parent

            repo_data = {
                "name" : repo_name,
                "template" : "None",
                "path" : repo.working_dir,
                "level" : level,
                "is_created" : 1
            }

            repo_template = repo_name.split('.')[-1] if '.' in repo_name and len(repo_name.split('.')[-1]) > 0 else 'None'
            
            if repo_template == "template":
                repo_data["template"] = "repository.template"
                repo_data["is_template"] = "1"
            else:
                repo_data["template"] = repo_template+".template"
                repo_data["is_template"] = "0"

            repo_data["parent"] = parent_name

            if repo_name in repos_by_name:
                if level < repos_by_name[repo_name]['level']:
                    repos_by_name[repo_name]['level'] = level 
            else:
                repos_by_name[repo_name] = repo_data

            repos.append(repo_data)

            for submodule in repo.submodules:
                    try:
                        subrepo = Repo(repo.working_dir+"/"+submodule.path)
                    except InvalidGitRepositoryError:
                        # print("[red]InvalidGitRepositoryError[/red]"+repo.working_dir+"/"+submodule.path)
                        continue
                    else:
                        repos.extend(recsearch(subrepo, repo, level))
            return repos

        repos = recsearch(org)

        for repo in planned:
            repo_data = {
                "name" : repo['name'],
                "template" : repo['template'],
                "path" : "",
                "parent" : repo['parent'],
                "level" : str(int(repos_by_name[repo['parent']]['level'])+1),
                "is_created" : 0
            }
            repos.append(repo_data)
            if not repo['name'] in repos_by_name:
                repos_by_name[repo['name']] = repo_data


        return repos
