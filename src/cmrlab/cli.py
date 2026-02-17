from typer import Typer
from typing import Any

# Import command groups - Typer requires these at registration time
# Heavy imports within command modules are lazy-loaded when commands run
from cmrlab.commands.repo import repo
from cmrlab.commands.docs import docs
from cmrlab.commands.org import org
from cmrlab.commands.submodules import submodules
from cmrlab.commands.config import app as config_app
from cmrlab.commands.utils import utils
from cmrlab.commands.wd import wd
from cmrlab.commands.ls import ls


"""Env variable name with the fallback path"""
config = "./.chimera-lab/settings.json"


"""Chimera-lab CLI app"""


class ChimeraLab(Typer):
    def __init__(self, *args: Any, **kwargs: Any):
        # Ensure Typer uses rich help/markup and keeps colors on.
        context_settings = kwargs.setdefault("context_settings", {})
        context_settings.setdefault("color", True)
        kwargs.setdefault("rich_markup_mode", "rich")
        kwargs.setdefault("no_args_is_help", True)
        kwargs.setdefault("invoke_without_command", True)

        super().__init__(*args, **kwargs)
        
        # Register command groups
        self.add_typer(org, name="org")
        self.add_typer(repo, name="repo")
        self.add_typer(docs, name="docs")
        self.add_typer(config_app, name="config")
        self.add_typer(submodules, name="submodules")
        self.add_typer(utils, name="utils")
        self.add_typer(wd, name="wd")
        self.add_typer(ls, name="ls")
