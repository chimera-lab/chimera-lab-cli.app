if __name__ == "__main__":
    from cli.app import ChimeraLab
    app = ChimeraLab(
        name="cmr",
        no_args_is_help=True,
        invoke_without_command=True,
        help="Manages chimera-lab based orgs"
    )
    app()
