"""Organization management commands."""

import xml.etree.ElementTree as ET
from typing import Any, Optional, Dict, List
from enum import Enum
from json import dumps

import typer
from rich.tree import Tree

from cmrlab.services.org_service import OrgService
from cmrlab.types.repository import RepoModel
from cmrlab.utils.console import console
from cmrlab.utils.rendering import (
    render_repos_table,
    render_repos_json,
    render_topic_repos_table,
    render_topic_repos_json,
    print_error,
)


class OutputFormat(str, Enum):
    """Output format options."""
    table = "table"
    json = "json"
    tree = "tree"
    graphml = "graphml"


class Org(typer.Typer):
    """Manage organization repositories."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.org_service = OrgService()

        @self.callback()
        def default() -> None:  # type: ignore[reportUnusedFunction]
            """List and manage organization repositories."""

        @self.command()
        def list(
            output: OutputFormat = typer.Option(
                OutputFormat.table,
                "--output",
                "-o",
                help="Output format (table, json, tree, graphml)"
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
            paths, template types, and hierarchy levels. Supports table, JSON, tree,
            and GraphML output. Optionally filter by suffix (e.g., .topic) or glob (e.g., cli*).
            """
            try:
                org_path = self.org_service.get_org_path()
                if not org_path:
                    print_error(
                        "Unable to locate organization path. "
                        "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
                    )
                    raise typer.Exit(1)

                repos = self.org_service.get_repos_by_filter(filter)
                if not repos:
                    console.print("[yellow]No repositories found[/yellow]")
                    return

                if output == OutputFormat.json:
                    render_repos_json(repos)
                elif output == OutputFormat.graphml:
                    # Convert filtered results to full RepoModel list
                    all_repos = self.org_service.get_all_repos()
                    filtered_repo_models = [r for r in all_repos if r.name in {name for name, _ in repos.items()}]
                    graphml_str = self._generate_repos_graphml(filtered_repo_models)
                    console.print(graphml_str)
                elif output == OutputFormat.tree:
                    # Convert filtered results to full RepoModel list
                    all_repos = self.org_service.get_all_repos()
                    filtered_repo_models = [r for r in all_repos if r.name in {name for name, _ in repos.items()}]
                    tree = Tree(":file_folder: Repositories")
                    
                    # Group by parent
                    by_parent: Dict[str, List[RepoModel]] = {}
                    for repo in filtered_repo_models:
                        parent_key = repo.parent if repo.parent else "root"
                        if parent_key not in by_parent:
                            by_parent[parent_key] = []
                        by_parent[parent_key].append(repo)
                    
                    # Add root repos
                    if "root" in by_parent:
                        for repo in sorted(by_parent["root"], key=lambda r: r.name):
                            tree.add(f"[cyan]{repo.name}[/cyan] [dim]({repo.template})[/dim]")
                    
                    console.print(tree)
                else:
                    render_repos_table(repos)

            except Exception as e:
                print_error(f"{e}")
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
                org_path = self.org_service.get_org_path()
                if not org_path:
                    print_error(
                        "Unable to locate organization path. "
                        "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
                    )
                    raise typer.Exit(1)

                topic_repos = self.org_service.get_topic_repos()

                if not topic_repos:
                    console.print("[yellow]No topic repositories found[/yellow]")
                    return

                if output == OutputFormat.json:
                    render_topic_repos_json(
                        topic_repos,
                        metadata_loader=self.org_service.load_repo_metadata
                    )
                else:
                    render_topic_repos_table(
                        topic_repos,
                        metadata_loader=self.org_service.load_repo_metadata
                    )

            except Exception as e:
                print_error(f"{e}")
                raise typer.Exit(1)

        @self.command()
        def tree(self) -> None:  # pyright: ignore[reportUnusedFunction]
            """Display repository structure as a hierarchical tree.
            
            Shows all repositories in the organization arranged in a tree structure
            based on parent-child relationships. Uses emoji icons and colors to
            distinguish different repository types (template, topic, project, etc.).
            """
            try:
                org_path = self.org_service.get_org_path()
                if not org_path:
                    print_error(
                        "Unable to locate organization path. "
                        "Set CHIMERA_LAB_CLI_ORG_PATH or run from within a chimera-lab organization."
                    )
                    raise typer.Exit(1)

                repos = self.org_service.get_all_repos()
                tree_view = Tree(":deciduous_tree: Repository Hierarchy")
                
                # Group repositories by parent
                repos_by_parent: Dict[str, List[RepoModel]] = {}
                for repo in repos:
                    parent = repo.parent if repo.parent else "[root]"
                    if parent not in repos_by_parent:
                        repos_by_parent[parent] = []
                    repos_by_parent[parent].append(repo)
                
                # Build tree recursively
                def add_repo_node(parent_name: str, node: Tree) -> None:
                    if parent_name in repos_by_parent:
                        for repo in sorted(repos_by_parent[parent_name], key=lambda r: r.name):
                            # Color and emoji based on template type
                            if 'template' in repo.template:
                                emoji = ":memo:"
                                color = "blue"
                            elif 'topic' in repo.template:
                                emoji = ":books:"
                                color = "cyan"
                            elif 'project' in repo.template:
                                emoji = ":rocket:"
                                color = "green"
                            else:
                                emoji = ":package:"
                                color = "yellow"
                            
                            repo_node = node.add(
                                f"[{color}]{emoji} {repo.name}[/{color}] [dim]{repo.template}[/dim]"
                            )
                            # Recursively add children
                            add_repo_node(repo.name, repo_node)
                
                # Start with root repositories
                add_repo_node("[root]", tree_view)
                console.print(tree_view)

            except Exception as e:
                print_error(f"{e}")
                raise typer.Exit(1)

    # ========================================================================
    # Helper Methods for GraphML Generation
    # ========================================================================
    
    def _generate_repos_graphml(self, repos: List[RepoModel]) -> str:
        """Generate GraphML XML for repository graph.
        
        Args:
            repos: List of repositories
            
        Returns:
            GraphML XML string
        """
        graphml = ET.Element("graphml", xmlns="http://graphml.graphdrawing.org/xmlns")
        
        # Define node attributes
        node_keys = [
            ("template", "string"),
            ("level", "int"),
            ("node_label", "string"),
            ("is_planned", "string")
        ]
        
        for key_name, key_type in node_keys:
            key = ET.SubElement(graphml, "key", id=key_name)
            key.set("attr.name", key_name)
            key.set("for", "node")
            key.set("attr.type", key_type)
        
        graph = ET.SubElement(graphml, "graph", edgedefault="directed")
        
        # Add nodes and edges
        for repo in repos:
            node = ET.SubElement(graph, "node", id=repo.name, label=repo.name)
            
            data = ET.SubElement(node, "data", key="template")
            data.text = str(repo.template)
            
            data = ET.SubElement(node, "data", key="level")
            data.text = str(repo.level)
            
            data = ET.SubElement(node, "data", key="is_planned")
            data.text = str(repo.is_planned)
            
            if repo.parent:
                ET.SubElement(graph, "edge", source=str(repo.name), target=str(repo.parent))
        
        xml_declaration = '<?xml version="1.0" encoding="utf-8"?>\n'
        xml_string = xml_declaration + ET.tostring(graphml, encoding="utf-8").decode("utf-8")
        return xml_string


org = Org(
    name="org",
    invoke_without_command=True,
    no_args_is_help=True,
)
