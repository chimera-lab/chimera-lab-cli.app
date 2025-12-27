"""Entry point for the chimera-lab CLI.

This module provides the main() function that is registered as the
console_scripts entry point in setup.py/pyproject.toml.
"""

from cmrlab.cli import ChimeraLab


def main() -> None:
    """Execute the CLI application."""
    app = ChimeraLab(
        name="cmr",
        no_args_is_help=True,
        invoke_without_command=True,
        help="Manages chimera-lab based orgs",
    )
    app()
