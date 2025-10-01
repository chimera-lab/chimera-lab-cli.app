from typing_extensions import Annotated
from typer import Typer, Argument
from rich.console import Console
from cmrlab.walker import Walker

class Wd(Typer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        @self.callback()
        def default():
            """Displays useful paths based on the current path or ENV configuration."""

        @self.command()
        def org(path: Annotated[str, Argument()] = "/"):
            out = Walker.path('.chimera-lab', env="CHIMERA_LAB_CLI_ORG_PATH")
            if not out:
                Console(stderr=True).print(f"Unable to find an org path.")
            print(out)

        @self.command()
        def repo(path: Annotated[str, Argument()] = "/"):
            out = Walker.path('.chimera-lab', env="CHIMERA_LAB_CLI_ORG_PATH")
            if not out:
                Console(stderr=True).print(f"Unable to find an org path.")
            print(out)
wd = Wd(
    name="wd",
    invoke_without_command=True,
    no_args_is_help=True,
)
