"""Entry point for python -m cmrlab."""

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


if __name__ == "__main__":
    main()
