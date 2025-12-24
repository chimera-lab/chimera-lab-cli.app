from typer import Typer
from rich.console import Console
from rich.table import Table
from enum import Enum
from json import dumps, loads
from cmrlab.walker import Walker

# Configuration path
config = ".chimera-lab/config/repos.json"

class GraphTemplatesTypes(str, Enum):
    text = "text"
    table = "table"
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
            if(not ignore_conf):
                repos = loads(open(Walker.get_org_path()+'/'+config).read())
                self.repos = Walker.get_repos(planned=repos['planned'], ignored=repos['ignored'])
            else:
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
            pass

graph = Graph(
    name="graph",
    invoke_without_command=True,
    no_args_is_help=True,
)
