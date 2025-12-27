"""Organization management commands."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from enum import Enum

import typer
from rich.table import Table

from cmrlab.core.walker import Walker
from cmrlab.core.org_config import (
    OrgConfig,
    ensure_org_config,
    load_org_config,
    save_org_config,
)
from cmrlab.utils.console import filter_repos_by_pattern, console
from cmrlab.utils.emoji import normalize_shortcodes_to_emoji
from cmrlab.types.repository import RepoModel


class OutputFormat(str, Enum):
    """Output format options."""
    table = "table"
    json = "json"


class Org(typer.Typer):
    """Manage organization repositories."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        @self.callback()
        def default() -> None:  # type: ignore[reportUnusedFunction]
            """List and manage organization repositories."""

        @self.command()
        def list(
            output: OutputFormat = typer.Option(
                OutputFormat.table,
                "--output",
                "-o",
                help="Output format (table or json)"
            ),
            filter: Optional[str] = typer.Option(
                None,
                "--filter",
                "-f",
                help="Filter by suffix (e.g., .topic) or glob (e.g., cli*)",
            ),
        ) -> None:  # pyright: ignore[reportUnusedFunction]
            """List all repositories in the organization.

            Displays all repositories discovered via Walker, including their names,
            paths, template types, and hierarchy levels. Supports table and JSON output.
            Optionally filter by suffix (e.g., .topic) or glob (e.g., cli*).
            """
            try:
                org_path = Walker.get_org_path()
                if not org_path:
                    console.print(
                        "[bold red]Error:[/bold red] Unable to locate organization path. "
                        "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
                    )
                    raise typer.Exit(1)

                repos = Walker.get_repos()
                if filter:
                    repos = filter_repos_by_pattern(repos, filter)
                if not repos:
                    console.print("[yellow]No repositories found[/yellow]")
                    return

                if output == OutputFormat.json:
                    self._output_json(repos)
                else:
                    self._output_table(repos)

            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(1)

        @self.command()
        def topic(
            output: OutputFormat = typer.Option(
                OutputFormat.table,
                "--output",
                "-o",
                help="Output format (table or json)"
            ),
        ) -> None:  # pyright: ignore[reportUnusedFunction]
            """List topic repositories with hierarchy and metadata.

            Displays all repositories ending with .topic, organized hierarchically.
            Includes parent relationships and metadata from .chimera-lab/meta.json when available.
            """
            try:
                org_path = Walker.get_org_path()
                if not org_path:
                    console.print(
                        "[bold red]Error:[/bold red] Unable to locate organization path. "
                        "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
                    )
                    raise typer.Exit(1)

                repos = Walker.get_repos()
                topic_repos = [r for r in repos if r.name.endswith(".topic")]

                if not topic_repos:
                    console.print("[yellow]No topic repositories found[/yellow]")
                    return

                if output == OutputFormat.json:
                    self._output_topic_json(topic_repos, org_path)
                else:
                    self._output_topic_table(topic_repos, org_path)

            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(1)

        @self.command()
        def init(
            org_name: Optional[str] = typer.Option(None, "--org-name", help="Override organization name"),
            github_org: Optional[str] = typer.Option(None, "--github-org", help="GitHub organization name"),
            template_root: Optional[str] = typer.Option(None, "--template-root", help="Template root relative to org (default: template.topic)"),
            slogan: Optional[str] = typer.Option(None, "--slogan", help="Organization slogan"),
            contact_email: Optional[str] = typer.Option(None, "--contact-email", help="Contact email"),
            contact_url: Optional[str] = typer.Option(None, "--contact-url", help="Contact URL"),
            output: OutputFormat = typer.Option(OutputFormat.table, "--output", "-o", help="Output format (table or json)"),
        ) -> None:  # pyright: ignore[reportUnusedFunction]
            """Create or refresh organization config at .chimera-lab/config/org.json."""
            try:
                config = ensure_org_config(
                    org_name=org_name,
                    github_org=github_org,
                    template_root=template_root,
                    slogan=slogan,
                    contact_email=contact_email,
                    contact_url=contact_url,
                )

                self._output_config(config, output)
            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(1)

        @self.command()
        def config(  # type: ignore[reportUnusedFunction]
            org_name: Optional[str] = typer.Option(None, "--org-name", help="Set organization name"),
            github_org: Optional[str] = typer.Option(None, "--github-org", help="Set GitHub organization name"),
            template_root: Optional[str] = typer.Option(None, "--template-root", help="Set template root (e.g., template.topic)"),
            slogan: Optional[str] = typer.Option(None, "--slogan", help="Set organization slogan"),
            contact_email: Optional[str] = typer.Option(None, "--contact-email", help="Set contact email"),
            contact_url: Optional[str] = typer.Option(None, "--contact-url", help="Set contact URL"),
            issues_file: Optional[str] = typer.Option(None, "--issues-file", help="Default issues file under .chimera-lab/config"),
            milestones_file: Optional[str] = typer.Option(None, "--milestones-file", help="Default milestones file under .chimera-lab/config"),
            labels_file: Optional[str] = typer.Option(None, "--labels-file", help="Default labels file under .chimera-lab/config"),
            repo_template: Optional[str] = typer.Option(None, "--repo-template", help="Default template for repo init"),
            repo_validate: Optional[bool] = typer.Option(None, "--repo-validate", help="Default validation flag for repo init (true/false)"),
            repo_copy_missing: Optional[bool] = typer.Option(None, "--repo-copy-missing", help="Default copy-missing flag for repo init (true/false)"),
            docs_template: Optional[str] = typer.Option(None, "--docs-template", help="Default template for docs fix"),
            docs_include_github: Optional[bool] = typer.Option(None, "--docs-include-github", help="Include .github docs by default (true/false)"),
            docs_overwrite: Optional[bool] = typer.Option(None, "--docs-overwrite", help="Overwrite existing docs by default (true/false)"),
            output: OutputFormat = typer.Option(OutputFormat.table, "--output", "-o", help="Output format (table or json)"),
        ) -> None:
            """Show and optionally update organization config."""

            try:
                config = load_org_config(create=True)
                updated = False

                def _set_attr(current: Optional[str], new_value: Optional[str], apply) -> bool:
                    if new_value is None:
                        return False
                    apply(new_value)
                    return True

                updated |= _set_attr(config.org_name, org_name, lambda v: setattr(config, "org_name", v))
                updated |= _set_attr(config.github_org, github_org, lambda v: setattr(config, "github_org", v))
                updated |= _set_attr(config.template_root, template_root, lambda v: setattr(config, "template_root", v))
                updated |= _set_attr(config.slogan, slogan, lambda v: setattr(config, "slogan", v))
                updated |= _set_attr(config.contact_email, contact_email, lambda v: setattr(config, "contact_email", v))
                updated |= _set_attr(config.contact_url, contact_url, lambda v: setattr(config, "contact_url", v))
                updated |= _set_attr(config.defaults.issues_file, issues_file, lambda v: setattr(config.defaults, "issues_file", v))
                updated |= _set_attr(config.defaults.milestones_file, milestones_file, lambda v: setattr(config.defaults, "milestones_file", v))
                updated |= _set_attr(config.defaults.labels_file, labels_file, lambda v: setattr(config.defaults, "labels_file", v))
                updated |= _set_attr(config.defaults.repo_init.template, repo_template, lambda v: setattr(config.defaults.repo_init, "template", v))
                updated |= _set_attr(config.defaults.docs_fix.template, docs_template, lambda v: setattr(config.defaults.docs_fix, "template", v))

                if repo_validate is not None:
                    config.defaults.repo_init.validate_repo = repo_validate
                    updated = True

                if repo_copy_missing is not None:
                    config.defaults.repo_init.copy_missing = repo_copy_missing
                    updated = True

                if docs_include_github is not None:
                    config.defaults.docs_fix.include_github = docs_include_github
                    updated = True

                if docs_overwrite is not None:
                    config.defaults.docs_fix.overwrite = docs_overwrite
                    updated = True

                if updated:
                    save_org_config(config)
                else:
                    console.print("[dim]No updates supplied; showing current config.[/dim]")

                self._output_config(config, output)

            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(1)

        @self.command()
        def check(
            output: OutputFormat = typer.Option(OutputFormat.table, "--output", "-o", help="Output format (table or json)"),
        ) -> None:  # pyright: ignore[reportUnusedFunction]
            """Validate organization config presence and required fields."""
            try:
                config = load_org_config(create=True)
                issues = []

                if not config.org_name:
                    issues.append("org_name is missing")
                if not config.github_org:
                    issues.append("github_org is missing")
                if not config.template_root:
                    issues.append("template_root is missing")

                if not config.defaults.issues_file:
                    issues.append("defaults.issues_file is missing")
                if not config.defaults.milestones_file:
                    issues.append("defaults.milestones_file is missing")
                if not config.defaults.labels_file:
                    issues.append("defaults.labels_file is missing")

                status = "ok" if not issues else "error"

                if output == OutputFormat.json:
                    payload = {
                        "status": status,
                        "issues": issues,
                        "config": config.model_dump(mode="python"),
                    }
                    console.print(json.dumps(payload, indent=2))
                else:
                    def _icon(ok: bool) -> str:
                        return normalize_shortcodes_to_emoji(":check_mark:" if ok else ":cross_mark:")

                    table = Table(title="Org Config Check")
                    table.add_column("Check", style="cyan")
                    table.add_column("Status", style="green")

                    table.add_row("org_name", _icon(bool(config.org_name)))
                    table.add_row("github_org", _icon(bool(config.github_org)))
                    table.add_row("template_root", _icon(bool(config.template_root)))
                    table.add_row("defaults.repo_init.validate", _icon(bool(config.defaults.repo_init.validate_repo)))
                    table.add_row("defaults.issues_file", _icon(bool(config.defaults.issues_file)))
                    table.add_row("defaults.milestones_file", _icon(bool(config.defaults.milestones_file)))
                    table.add_row("defaults.labels_file", _icon(bool(config.defaults.labels_file)))

                    if config.slogan:
                        table.add_row("slogan", _icon(True))
                    if config.contact_email:
                        table.add_row("contact_email", _icon(True))
                    if config.contact_url:
                        table.add_row("contact_url", _icon(True))

                    console.print(table)

                    if issues:
                        console.print("[bold red]Issues:[/bold red]")
                        for item in issues:
                            console.print(f"  • {item}")

                if issues:
                    raise typer.Exit(1)

            except typer.Exit:
                raise
            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(1)

    @staticmethod
    def _output_table(repos: List[RepoModel]) -> None:
        """Display repositories as a Rich table.

        Args:
            repos: List of RepoModel instances to display.
        """
        table = Table(title="Repositories")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Template", style="magenta")
        table.add_column("Level", style="green", justify="right")
        table.add_column("Path", style="dim")

        for repo in repos:
            table.add_row(
                repo.name,
                repo.template or "—",
                str(repo.level),
                repo.path
            )

        console.print(table)

    @staticmethod
    def _output_json(repos: List[RepoModel]) -> None:
        """Display repositories as JSON.

        Args:
            repos: List of RepoModel instances to display.
        """
        output_data: List[Dict[str, Any]] = [
            {
                "name": repo.name,
                "template": repo.template,
                "level": repo.level,
                "path": repo.path,
                "parent": repo.parent,
                "is_template": repo.is_template,
                "is_planned": repo.is_planned,
            }
            for repo in repos
        ]

        console.print(json.dumps(output_data, indent=2))

    @staticmethod
    def _load_metadata(repo_path: Path) -> Optional[Dict[str, Any]]:
        """Load metadata from .chimera-lab/meta.json if it exists.

        Args:
            repo_path: Path to the repository.

        Returns:
            Dictionary with metadata or None if not found.
        """
        meta_file = repo_path / ".chimera-lab" / "meta.json"
        if not meta_file.exists():
            return None
        try:
            return json.loads(meta_file.read_text(encoding="utf-8"))
        except Exception:
            return None

    @staticmethod
    def _output_topic_table(repos: List[RepoModel], org_path: str) -> None:
        """Display topic repositories as a hierarchical Rich table.

        Args:
            repos: List of topic RepoModel instances.
            org_path: Path to the organization root.
        """
        table = Table(title="Topic Repositories")
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Level", style="green", justify="right")
        table.add_column("Parent", style="yellow")
        table.add_column("Description", style="dim")

        for repo in sorted(repos, key=lambda r: (r.level, r.name)):
            # Load metadata to get description
            repo_path = Path(repo.path)
            metadata = Org._load_metadata(repo_path)
            description = metadata.get("description", "") if metadata else ""

            # Truncate long descriptions
            if len(description) > 40:
                description = description[:37] + "…"

            # Add hierarchy indentation
            indent = "  " * repo.level if repo.level > 0 else ""
            display_name = f"{indent}{repo.name}"

            table.add_row(
                display_name,
                str(repo.level),
                repo.parent or "—",
                description
            )

        console.print(table)

    @staticmethod
    def _output_topic_json(repos: List[RepoModel], org_path: str) -> None:
        """Display topic repositories as JSON with metadata.

        Args:
            repos: List of topic RepoModel instances.
            org_path: Path to the organization root.
        """
        output_data: List[Dict[str, Any]] = []

        for repo in sorted(repos, key=lambda r: (r.level, r.name)):
            repo_path = Path(repo.path)
            metadata = Org._load_metadata(repo_path)

            repo_dict: Dict[str, Any] = {
                "name": repo.name,
                "level": repo.level,
                "path": repo.path,
                "parent": repo.parent or None,
                "is_template": repo.is_template,
            }

            if metadata:
                repo_dict["metadata"] = metadata

            output_data.append(repo_dict)

        console.print(json.dumps(output_data, indent=2))

    @staticmethod
    def _output_config(config: OrgConfig, output: OutputFormat) -> None:
        """Render organization config."""
        if output == OutputFormat.json:
            console.print(json.dumps(config.model_dump(mode="python"), indent=2))
            return

        table = Table(title="Organization Config")
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")

        table.add_row("org_name", config.org_name)
        table.add_row("github_org", config.github_org)
        table.add_row("slogan", config.slogan or "—")
        table.add_row("contact_email", config.contact_email or "—")
        table.add_row("contact_url", config.contact_url or "—")
        table.add_row("template_root", config.template_root)
        table.add_row("version", str(config.version))
        table.add_row("updated_at", config.updated_at or "—")
        table.add_row("defaults.issues_file", config.defaults.issues_file)
        table.add_row("defaults.milestones_file", config.defaults.milestones_file)
        table.add_row("defaults.labels_file", config.defaults.labels_file)
        table.add_row("defaults.repo_init.template", config.defaults.repo_init.template or "—")
        table.add_row("defaults.repo_init.validate", str(config.defaults.repo_init.validate_repo))
        table.add_row("defaults.repo_init.copy_missing", str(config.defaults.repo_init.copy_missing))
        table.add_row("defaults.docs_fix.template", config.defaults.docs_fix.template or "—")
        table.add_row("defaults.docs_fix.include_github", str(config.defaults.docs_fix.include_github))
        table.add_row("defaults.docs_fix.overwrite", str(config.defaults.docs_fix.overwrite))

        console.print(table)


org = Org(
    name="org",
    invoke_without_command=True,
    no_args_is_help=True,
)
