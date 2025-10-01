from cmrlab.app import ChimeraLab
def main():
    app = ChimeraLab(
        name="cmr",
        no_args_is_help=True,
        invoke_without_command=True,
        help="Manages chimera-lab based orgs"
    )
    app()
