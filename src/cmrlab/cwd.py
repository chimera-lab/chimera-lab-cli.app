from typing_extensions import Annotated
from typer import Typer, Argument
from rich.console import Console
from cmrlab.walker import Walker
from typing import Any

class Cwd(Typer):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def default(): #type: ignore[reportUnusedFunction]
            """Displays useful paths based on the current path or ENV configuration."""

        @self.command()
        def org(path: Annotated[str, Argument()] = "/") -> None : # pyright: ignore[reportUnusedFunction]
            """Displays path of the current working organization"""
            out: str = Walker.get_org_path()
            if not out:
                Console(stderr=True).print(f"Unable to find an org path.")
            print(out)

        @self.command()
        def repo(path: Annotated[str, Argument()] = "/") -> None : # pyright: ignore[reportUnusedFunction]
            """Displays path of the current working repository"""
            out = Walker.get_repo_path()
            if not out:
                Console(stderr=True).print(f"Unable to find an org path.")
            print(out)

cwd = Cwd(
    name="cwd",
    invoke_without_command=True,
    no_args_is_help=True,
)
