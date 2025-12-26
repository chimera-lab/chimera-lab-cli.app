from typer import Typer
from rich.console import Console
from rich.tree import Tree
from rich.table import Table
from enum import Enum
from json import dumps, loads
from pathlib import Path
from cmrlab.core.walker import Walker

# Configuration path
config = ".chimera-lab/config/repo.json"

class GraphTemplatesTypes(str, Enum):
    text = "text"
    table = "table"
    tree = "tree"
    json = "json"
    graphml = "graphml"

class Graph(Typer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        @self.callback()
        def default(
            ignore_conf: bool = False
        ):
            """Manages analytics graphs"""
            base_path = Walker.get_repo_path()
            config_path = Path(base_path) / config if base_path else Path(config)

            if not ignore_conf and config_path.exists():
                _ = loads(config_path.read_text())

            self.repos = Walker.get_repos()

        @self.command()
        def repos(
            output: GraphTemplatesTypes = GraphTemplatesTypes.json
        ):
            if output == "json":
                # Convert Pydantic models to dicts
                repos_data = [repo.model_dump() for repo in self.repos]
                print(dumps(repos_data, indent=4, sort_keys=True))
            if output == "graphml":
                import xml.etree.ElementTree as ET

                graphml = ET.Element("graphml", xmlns="http://graphml.graphdrawing.org/xmlns")

                node_keys = [
                    ("template", "string"),
                    ("level", "int"),
                    ("node_label", "string"),
                    ("is_planned", "string")
                ]

                for node in node_keys:
                    key = ET.SubElement(graphml ,"key", id=node[0])
                    key.set("attr.name", node[0])
                    key.set("for", "node")
                    key.set("attr.type", node[1])

                graph = ET.SubElement(graphml, "graph", edgedefault="directed")

                for repo in self.repos:
                    node = ET.SubElement(graph, "node", id=repo.name, label=repo.name)
                    data = ET.SubElement(node, "data", key="template")
                    data.text = str(repo.template)
                    data = ET.SubElement(node, "data", key="level")
                    data.text = str(repo.level)
                    data = ET.SubElement(node, "data", key="is_planned")
                    data.text = str(repo.is_planned)
                    if repo.parent:
                        edge = ET.SubElement(graph, "edge", source=str(repo.name), target=str(repo.parent))

                xml_declaration = '<?xml version="1.0" encoding="utf-8"?>\n'
                xml_string = xml_declaration + ET.tostring(graphml, encoding="utf-8").decode("utf-8")

                print(xml_string)

            if output == "tree":
                console = Console()
                tree = Tree("🗂️  Repositories")
                
                # Group by parent
                by_parent = {}
                for repo in self.repos:
                    parent_key = repo.parent if repo.parent else "root"
                    if parent_key not in by_parent:
                        by_parent[parent_key] = []
                    by_parent[parent_key].append(repo)
                
                # Add root repos
                if "root" in by_parent:
                    for repo in sorted(by_parent["root"], key=lambda r: r.name):
                        tree.add(f"[cyan]{repo.name}[/cyan] [dim]({repo.template})[/dim]")
                
                console.print(tree)

        @self.command()
        def template(
            output: GraphTemplatesTypes = GraphTemplatesTypes.text
        ):
            """Return analytics about the organization templates"""
            repos_count = {}
            for repo in self.repos:
                if repo.template in repos_count:
                    repos_count[repo.template] += 1
                else:
                    repos_count[repo.template] = 1

            if output == "text":
                for key in repos_count.keys():
                    val = str(repos_count[key])
                    if len(key) > 7:
                        print(key+"\t"+val)
                    else:
                        print(key+"\t\t"+val)

            if output == "table":
                table = Table("Name", "Count")
                for key in repos_count.keys():
                    table.add_row(key, str(repos_count[key]))
                Console().print(table)

            if output == "json":
                print(dumps(repos_count))


            if output == "tree":
                console = Console()
                tree = Tree("📊 Template Usage (repo → template → role)")

                # Sort repositories by name for stable output
                for repo in sorted(self.repos, key=lambda r: r.name):
                    repo_node = tree.add(f"[cyan]{repo.name}[/cyan]")
                    template_node = repo_node.add(f"[magenta]{repo.template}[/magenta]")
                    role = "template" if repo.is_template else "uses"
                    role_color = "green" if repo.is_template else "dim"
                    template_node.add(f"[{role_color}]{role}[/{role_color}]")

                console.print(tree)

            if output == "graphml":
                import xml.etree.ElementTree as ET

                if repo.name == 'repository.template':
                    pass

                graphml = ET.Element("graphml", xmlns="http://graphml.graphdrawing.org/xmlns")

                node_keys = [
                    ("is_template", "int"),
                ]

                for node in node_keys:
                    key = ET.SubElement(graphml ,"key", id=node[0])
                    key.set("attr.name", node[0])
                    key.set("for", "node")
                    key.set("attr.type", node[1])

                graph = ET.SubElement(graphml, "graph", edgedefault="directed")

                for repo in self.repos:
                    node = ET.SubElement(graph, "node", id=repo.name, label=repo.name)
                    data = ET.SubElement(node, "data", key="is_created")
                    data.text = str(repo.is_planned)
                    data = ET.SubElement(node, "data", key="is_template")
                    data.text = str(repo.is_template)

                    if repo.parent:
                        edge = ET.SubElement(graph, "edge", source=str(repo.name), target=str(repo.template))

                xml_declaration = '<?xml version="1.0" encoding="utf-8"?>\n'
                xml_string = xml_declaration + ET.tostring(graphml, encoding="utf-8").decode("utf-8")

                print(xml_string)

        @self.command()
        def tree():
            """Display repository structure as a hierarchical tree"""
            console = Console()
            tree = Tree("🌳 Repository Hierarchy")
            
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
                        add_repo_node(repo.name, repo_node)
            
            # Start with root repositories
            add_repo_node("[root]", tree)
            
            console.print(tree)

graph = Graph(
    name="graph",
    invoke_without_command=True,
    no_args_is_help=True,
)
