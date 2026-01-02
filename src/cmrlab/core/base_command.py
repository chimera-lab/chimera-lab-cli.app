"""Base Typer command with common configuration.

All command groups should inherit from ``BaseCommand`` to ensure
consistent Rich markup, color support, and help behavior across the CLI.
"""

from __future__ import annotations

from typing import Any

import typer


class BaseCommand(typer.Typer):
    """Shared Typer base class with sane defaults."""

    def __init__(self, *args: Any, add_default_callback: bool = True, **kwargs: Any) -> None:
        context_settings = kwargs.setdefault("context_settings", {})
        context_settings.setdefault("color", True)
        kwargs.setdefault("rich_markup_mode", "rich")
        kwargs.setdefault("no_args_is_help", True)
        kwargs.setdefault("invoke_without_command", True)

        super().__init__(*args, **kwargs)

        if add_default_callback:
            self._add_default_callback()

    def _add_default_callback(self) -> None:
        """Attach a default callback that shows help when no subcommand is invoked."""

        @self.callback(invoke_without_command=True)
        def _default(ctx: typer.Context) -> None:  # pragma: no cover - trivial glue
            if ctx.invoked_subcommand is None:
                typer.echo(ctx.get_help())
