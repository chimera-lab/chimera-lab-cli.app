"""Utilities command group - system and workspace utilities."""

from typing import Any

import typer

from cmrlab.commands.cache import app as cache_app
from cmrlab.commands.graph import graph as graph_app
from cmrlab.commands.metric import metric as metric_app


class Utils(typer.Typer):
    """System and workspace utilities."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def default() -> None:  # type: ignore[reportUnusedFunction]
            """System and workspace utilities."""

        # Register utility command groups
        self.add_typer(cache_app, name="cache")
        self.add_typer(metric_app, name="metric")
        self.add_typer(graph_app, name="graph")


utils = Utils(
    name="utils",
    invoke_without_command=True,
    no_args_is_help=True,
)
