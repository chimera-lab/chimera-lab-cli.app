from pathlib import Path
from json import loads
from typing import Any, List
from typing_extensions import Annotated
from typer import Typer, Argument
from cmrlab.walker import Walker
from .types.issues import IssueCollection
from rich import print

class Repo(Typer):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def default(): #type: ignore[reportUnusedFunction]
            """Manage repositories within an organization, including issues, milestones, and labels."""

        @self.command()
        def issues() -> None : # pyright: ignore[reportUnusedFunction]
            """Creates issues based on repository ./.chimera-lab/issues.json"""
            
            """Issues file path"""
            issues_path: Path = Path(Walker.get_repo_path()+str('/.chimera-lab/issues.json'))
            if issues_path.is_file():
                """Issues file string"""
                issues: IssueCollection = IssueCollection(items=loads(issues_path.read_text()))
                print(type(issues))
            else:
                print("[red]./chimera-lab/issues.json missing from repository[/red]")
                exit(1)

        @self.command()
        def milestones() -> None : # pyright: ignore[reportUnusedFunction]
            """Creates milestones based on repository milestones (${CURRENT_REPO_PATH}.chimera-lab/milestones.json) or organization milestones (${ORG_PATH}.chimera-lab/milestones.json)"""
            print("milestones")

        @self.command()
        def labels(type: Annotated[List[str], Argument()]) -> None : # pyright: ignore[reportUnusedFunction]
            """Creates issues based on repository ./.chimera-lab/issues.json"""
            print("labels")
            print(type)

repo = Repo(
    name="repo",
    invoke_without_command=True,
    no_args_is_help=True,
)
