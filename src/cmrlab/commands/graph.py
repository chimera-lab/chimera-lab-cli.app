"""Graph generation commands for organization analytics.

Commands for generating various graph outputs:
- cmr utils graph template - Show template usage statistics

Note: Graph commands are now part of the utils/ command group.
Repository and tree visualizations have been moved to 'cmr org list' and 'cmr org tree'.
"""

import xml.etree.ElementTree as ET
from enum import Enum
from json import dumps
from typing import Any, List

import typer
from rich.table import Table
from rich.tree import Tree

from cmrlab.services.org_service import OrgService
from cmrlab.types.repository import RepoModel
from cmrlab.utils.console import console


class GraphOutputFormat(str, Enum):
    """Output format options for graph commands."""
    text = "text"
    table = "table"
    tree = "tree"
    json = "json"
    graphml = "graphml"


class Graph(typer.Typer):
    """Graph generation for organization analytics."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.org_service = OrgService()
        
        # Register commands
        self.command()(self.template)
    
    def template(
        self,
        output: GraphOutputFormat = GraphOutputFormat.text
    ) -> None:
        """Show template usage statistics across repositories.
        
        Args:
            output: Output format (text, table, json, tree, graphml)
        """
        repos = self.org_service.get_all_repos()
        stats = self.org_service.get_org_stats()
        
        if output == GraphOutputFormat.text:
            for template, count in stats.by_template.items():
                spacing = "\t" if len(template) > 7 else "\t\t"
                console.print(f"{template}{spacing}{count}")
        
        elif output == GraphOutputFormat.table:
            table = Table("Template", "Count", title="Template Usage")
            for template, count in sorted(stats.by_template.items()):
                table.add_row(template, str(count))
            console.print(table)
        
        elif output == GraphOutputFormat.json:
            console.print(dumps(stats.by_template, indent=2))
        
        elif output == GraphOutputFormat.tree:
            tree = Tree(":bar_chart: Template Usage (repo → template → role)")
            
            for repo in sorted(repos, key=lambda r: r.name):
                repo_node = tree.add(f"[cyan]{repo.name}[/cyan]")
                template_node = repo_node.add(f"[magenta]{repo.template}[/magenta]")
                role = "template" if repo.is_template else "uses"
                role_color = "green" if repo.is_template else "dim"
                template_node.add(f"[{role_color}]{role}[/{role_color}]")
            
            console.print(tree)
        
        elif output == GraphOutputFormat.graphml:
            graphml_str = self._generate_template_graphml(repos)
            console.print(graphml_str)

        @self.command()
        def tree():
            """Display repository structure as a hierarchical tree"""
            tree = Tree(":deciduous_tree: Repository Hierarchy")
            
            # Group repositories by parent
            repos_by_parent = {}
            for repo in self.repos:
                parent = repo.parent if repo.parent else "[root]"
                if parent not in repos_by_parent:
                    repos_by_parent[parent] = []
                repos_by_parent[parent].append(repo)
            
            # Build tree starting from root
            def add_repo_node(parent_name, node):
                if parent_name in repos_by_parent:
                    for repo in sorted(repos_by_parent[parent_name], key=lambda r: r.name):
                        # Color based on template type
                        if 'template' in repo.template:
                            emoji = "📝"
                            color = "blue"
                        elif 'topic' in repo.template:
                            emoji = "📚"
                            color = "cyan"
                        elif 'project' in repo.template:
                            emoji = "🚀"
                            color = "green"
                        else:
                            emoji = "📦"
                            color = "yellow"
                        
                        repo_node = node.add(
                            f"[{color}]{emoji} {repo.name}[/{color}] [dim]{repo.template}[/dim]"
                        )
                        # Recursively add children
    
    
    # ========================================================================
    # Helper Methods for GraphML Generation
    # ========================================================================
    
    def _generate_template_graphml(self, repos: List[RepoModel]) -> str:
        """Generate GraphML XML for template usage graph.
        
        Args:
            repos: List of repositories
            
        Returns:
            GraphML XML string
        """
        graphml = ET.Element("graphml", xmlns="http://graphml.graphdrawing.org/xmlns")
        
        # Define node attributes
        node_keys = [
            ("is_template", "int"),
            ("is_created", "string")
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
            
            data = ET.SubElement(node, "data", key="is_created")
            data.text = str(not repo.is_planned)
            
            data = ET.SubElement(node, "data", key="is_template")
            data.text = str(int(repo.is_template))
            
            if repo.parent:
                ET.SubElement(graph, "edge", source=str(repo.name), target=str(repo.template))
        
        xml_declaration = '<?xml version="1.0" encoding="utf-8"?>\n'
        xml_string = xml_declaration + ET.tostring(graphml, encoding="utf-8").decode("utf-8")
        return xml_string

# ============================================================================
# Module Export
# ============================================================================

# Create instance for CLI registration
graph = Graph(
    name="graph",
    invoke_without_command=True,
    no_args_is_help=True,
    help="Generate analytics graphs"
)
