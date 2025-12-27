from typer import Typer
from typing import Any

# Import command groups from commands package
from cmrlab.commands.wd import wd
from cmrlab.commands.repo import repo
from cmrlab.commands.docs import docs
from cmrlab.commands.org import org
from cmrlab.commands.template import template
from cmrlab.commands.submodules import submodules
from cmrlab.commands.graph import Graph
from cmrlab.commands.config import app as config_app
from cmrlab.commands.agents import app as agents_app
from cmrlab.commands.prompts import app as prompts_app
from cmrlab.commands.knowledge import app as knowledge_app

"""Env variable name with the fallback path"""
config = "./.chimera-lab/config/repos.json"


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
        self.add_typer(config_app, name="config")
        self.add_typer(agents_app, name="agents")
        self.add_typer(prompts_app, name="prompts")
        self.add_typer(knowledge_app, name="knowledge")
        self.add_typer(wd, name="wd")
        self.add_typer(repo, name="repo")
        self.add_typer(docs, name="docs")
        self.add_typer(org, name="org")
        self.add_typer(template, name="template")
        graph = Graph(name="graph", help="Generate analytics graphs")
        self.add_typer(graph)
        self.add_typer(submodules, name="submodules")
