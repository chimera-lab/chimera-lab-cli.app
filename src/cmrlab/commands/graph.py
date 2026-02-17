"""Graph generation commands for organization analytics.

Three-level command structure: cmr utils graph {object} {type}
- cmr utils graph template relation - Template→repo relationships
- cmr utils graph repo hierarchy - Repository parent-child graph
- cmr utils graph docs structure - Documentation directory structure
- cmr utils graph agents structure - Agent file organization

Note: For statistical metrics, use 'cmr utils metric' commands.
Graphviz DOT format support with rendering to PNG/SVG.
"""

from enum import Enum
from pathlib import Path
from typing import Any, List, Dict, Optional

import typer
from rich.tree import Tree

from cmrlab.core.path_resolver import PathResolver
from cmrlab.services.org_service import OrgService
from cmrlab.types.repository import RepoModel
from cmrlab.utils.console import console
from cmrlab.utils.graphviz_helper import GraphvizGenerator
from cmrlab.utils.plantuml_helper import PlantUMLGenerator
from cmrlab.utils.frontmatter import FrontmatterParser
from cmrlab.core.markdown_ast import MarkdownASTParser
from cmrlab.core.file_filter import get_markdown_files


class GraphOutputFormat(str, Enum):
    """Output format options for graph commands."""
    tree = "tree"
    dot = "dot"
    png = "png"
    svg = "svg"


# ============================================================================
# Template Graph Commands
# ============================================================================

class TemplateGraph(typer.Typer):
    """Template-related graph visualizations."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.org_service = OrgService()
        
        # Register type commands
        self.command(name="relation")(self.relation)
    
    def relation(
        self,
        output: GraphOutputFormat = GraphOutputFormat.tree,
        output_file: Optional[Path] = typer.Option(None, "--output-file", "-o", help="Output file path")
    ) -> None:
        """Show template→repository relationships.
        
        Visualizes which repositories use which templates, showing
        the template usage patterns across the organization.
        
        Args:
            output: Output format (tree, dot, png, svg)
            output_file: Output file path (default: docs/diagrams/template-relation.{format})
        """
        repos = self.org_service.get_all_repos()
        
        # Set default output path if not specified and not tree format
        if output_file is None and output != GraphOutputFormat.tree:
            repo_root = PathResolver.get_repo_path() or Path.cwd()
            output_file = repo_root / "docs" / "diagrams" / f"template-relation.{output.value}"
            output_file.parent.mkdir(parents=True, exist_ok=True)
        
        if output == GraphOutputFormat.tree:
            # Rich Tree visualization
            tree = Tree(":bar_chart: Template Usage (repo → export → role)")
            
            for repo in sorted(repos, key=lambda r: r.name):
                repo_node = tree.add(f"[cyan]{repo.name}[/cyan]")
                template_node = repo_node.add(f"[magenta]{repo.template}[/magenta]")
                role = "template" if repo.is_template else "uses"
                role_color = "green" if repo.is_template else "dim"
                template_node.add(f"[{role_color}]{role}[/{role_color}]")
            
            console.print(tree)
        
        else:
            # Graphviz generation
            if not GraphvizGenerator.check_available():
                console.print("[bold red]Error:[/bold red] graphviz library not installed")
                console.print("Install with: pip install graphviz>=0.20.3")
                raise typer.Exit(1)
            
            graph = GraphvizGenerator.create_digraph(
                "template_usage",
                comment="Template Usage Graph"
            )
            
            # Add nodes for all repos
            for repo in repos:
                style_type = GraphvizGenerator.get_repo_style_type(repo.template)
                label = f"{repo.name}\\n({repo.template})"
                GraphvizGenerator.add_node(
                    graph,
                    node_id=repo.name,
                    label=label,
                    style_type=style_type
                )
            
            # Add edges: repository -> template
            templates_seen = set()
            for repo in repos:
                if repo.template and repo.template != "None":
                    # Add template node if not seen
                    if repo.template not in templates_seen:
                        GraphvizGenerator.add_node(
                            graph,
                            node_id=repo.template,
                            label=repo.template,
                            style_type="template"
                        )
                        templates_seen.add(repo.template)
                    
                    # Add edge
                    GraphvizGenerator.add_edge(
                        graph,
                        src=repo.name,
                        dst=repo.template,
                        label="uses",
                        style_type="template"
                    )
            
            # Render
            GraphvizGenerator.render(
                graph,
                format=output.value,
                output_path=output_file
            )
            
            if output_file:
                console.print(f"[green]Graph saved to:[/green] {output_file}")


# ============================================================================
# Repository Graph Commands
# ============================================================================

class RepoGraph(typer.Typer):
    """Repository-related graph visualizations."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.org_service = OrgService()
        
        # Register type commands
        self.command(name="hierarchy")(self.hierarchy)
    
    def hierarchy(
        self,
        output: GraphOutputFormat = GraphOutputFormat.tree,
        output_file: Optional[Path] = typer.Option(None, "--output-file", "-o", help="Output file path"),
        filter: Optional[str] = typer.Option(None, "--filter", "-f", help="Filter by suffix or glob")
    ) -> None:
        """Show repository parent-child hierarchy.
        
        Visualizes the complete organizational structure showing
        parent-child relationships between repositories.
        
        Args:
            output: Output format (tree, dot, png, svg)
            output_file: Output file path (default: docs/diagrams/repo-hierarchy.{format})
            filter: Filter by suffix (e.g., .topic) or glob (e.g., cli*)
        """
        repos = self.org_service.get_repos_by_filter(filter)
        all_repos = self.org_service.get_all_repos()
        
        # Set default output path if not specified and not tree format
        if output_file is None and output != GraphOutputFormat.tree:
            repo_root = PathResolver.get_repo_path() or Path.cwd()
            output_file = repo_root / "docs" / "diagrams" / f"repo-hierarchy.{output.value}"
            output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert dict to list of RepoModel if needed
        if isinstance(repos, dict):
            repo_names = set(repos.keys())
            repos = [r for r in all_repos if r.name in repo_names]
        
        if output == GraphOutputFormat.tree:
            # Rich Tree visualization (recursive)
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
        
        else:
            # Graphviz generation
            if not GraphvizGenerator.check_available():
                console.print("[bold red]Error:[/bold red] graphviz library not installed")
                console.print("Install with: pip install graphviz>=0.20.3")
                raise typer.Exit(1)
            
            graph = GraphvizGenerator.create_digraph(
                "repo_hierarchy",
                comment="Repository Hierarchy Graph"
            )
            
            # Add nodes
            for repo in repos:
                style_type = GraphvizGenerator.get_repo_style_type(repo.template)
                label = f"{repo.name}\\nLevel: {repo.level}"
                GraphvizGenerator.add_node(
                    graph,
                    node_id=repo.name,
                    label=label,
                    style_type=style_type
                )
            
            # Add edges: child -> parent
            for repo in repos:
                if repo.parent:
                    GraphvizGenerator.add_edge(
                        graph,
                        src=repo.name,
                        dst=repo.parent,
                        label=f"L{repo.level}",
                        style_type="hierarchy"
                    )
            
            # Render
            GraphvizGenerator.render(
                graph,
                format=output.value,
                output_path=output_file
            )
            
            if output_file:
                console.print(f"[green]Graph saved to:[/green] {output_file}")


# ============================================================================
# Documentation Graph Commands
# ============================================================================

class DocsGraph(typer.Typer):
    """Documentation-related graph visualizations."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        
        # Register type commands
        self.command(name="structure")(self.structure)
    
    def structure(
        self,
        repo_path: Optional[Path] = typer.Argument(None, help="Repository path (default: current directory)"),
        output: GraphOutputFormat = GraphOutputFormat.tree,
        output_file: Optional[Path] = typer.Option(None, "--output-file", "-o", help="Output file path")
    ) -> None:
        """Show documentation directory structure.
        
        Visualizes documentation files grouped by directory,
        showing the document organization within the repository.
        
        Args:
            repo_path: Path to repository (default: current directory)
            output: Output format (tree, dot, png, svg)
            output_file: Output file path (default: docs/diagrams/docs-structure.{format})
        """
        if repo_path is None:
            # Use PathResolver to find closest repo, fallback to cwd
            repo_path = PathResolver.get_repo_path() or Path.cwd()
        else:
            repo_path = repo_path.resolve()
        
        # Set default output path if not specified and not tree format
        if output_file is None and output != GraphOutputFormat.tree:
            output_file = repo_path / "docs" / "diagrams" / f"docs-structure.{output.value}"
            output_file.parent.mkdir(parents=True, exist_ok=True)
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {repo_path}")
            raise typer.Exit(1)
        
        # Get all markdown files
        md_files = get_markdown_files(repo_path)
        
        # Group by directory
        dirs: Dict[str, List[Path]] = {}
        for file in md_files:
            try:
                rel_path = file.relative_to(repo_path)
                dir_path = str(rel_path.parent) if rel_path.parent != Path('.') else '.'
                if dir_path not in dirs:
                    dirs[dir_path] = []
                dirs[dir_path].append(file)
            except ValueError:
                continue
        
        if output == GraphOutputFormat.tree:
            # Rich Tree visualization
            tree_view = Tree(":books: Documentation Structure")
            
            # Sort directories by path
            for dir_path in sorted(dirs.keys()):
                dir_node = tree_view.add(f"[cyan]{dir_path}/[/cyan] [dim]({len(dirs[dir_path])} files)[/dim]")
                for file in sorted(dirs[dir_path]):
                    rel_path = file.relative_to(repo_path)
                    dir_node.add(f"[magenta]{rel_path.name}[/magenta]")
            
            console.print(tree_view)
        
        else:
            # Graphviz generation
            if not GraphvizGenerator.check_available():
                console.print("[bold red]Error:[/bold red] graphviz library not installed")
                console.print("Install with: pip install graphviz>=0.20.3")
                raise typer.Exit(1)
            
            graph = GraphvizGenerator.create_digraph(
                "docs_structure",
                comment="Documentation Structure Graph"
            )
            
            # Add directory nodes
            for dir_path in dirs.keys():
                GraphvizGenerator.add_node(
                    graph,
                    node_id=f"dir_{dir_path}",
                    label=f"{dir_path}/\\n({len(dirs[dir_path])} files)",
                    style_type="topic"
                )
            
            # Add file nodes and edges
            for dir_path, files in dirs.items():
                for file in files:
                    rel_path = file.relative_to(repo_path)
                    file_id = str(rel_path).replace("/", "_").replace(".", "_")
                    
                    GraphvizGenerator.add_node(
                        graph,
                        node_id=file_id,
                        label=rel_path.name,
                        style_type="default",
                        shape="note"
                    )
                    
                    GraphvizGenerator.add_edge(
                        graph,
                        src=f"dir_{dir_path}",
                        dst=file_id,
                        style_type="dependency"
                    )
            
            # Render
            GraphvizGenerator.render(
                graph,
                format=output.value,
                output_path=output_file
            )
            
            if output_file:
                console.print(f"[green]Graph saved to:[/green] {output_file}")


# ============================================================================
# Agent Graph Commands
# ============================================================================

class AgentsGraph(typer.Typer):
    """Agent-related graph visualizations."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        
        # Register type commands
        self.command(name="structure")(self.structure)
        self.command(name="relation")(self.relation)
    
    def structure(
        self,
        repo_path: Optional[Path] = typer.Argument(None, help="Repository path (default: current directory)"),
        output: GraphOutputFormat = GraphOutputFormat.tree,
        output_file: Optional[Path] = typer.Option(None, "--output-file", "-o", help="Output file path")
    ) -> None:
        """Show agent file organization.
        
        Visualizes agent files and their structure within the
        .github/agents/ directory of the repository.
        
        Args:
            repo_path: Path to repository (default: current directory)
            output: Output format (tree, dot, png, svg)
            output_file: Output file path (default: docs/diagrams/agents-structure.{format})
        """
        if repo_path is None:
            # Use PathResolver to find closest repo, fallback to cwd
            repo_path = PathResolver.get_repo_path() or Path.cwd()
        else:
            repo_path = repo_path.resolve()
        
        # Set default output path if not specified and not tree format
        if output_file is None and output != GraphOutputFormat.tree:
            output_file = repo_path / "docs" / "diagrams" / f"agents-structure.{output.value}"
            output_file.parent.mkdir(parents=True, exist_ok=True)
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {repo_path}")
            raise typer.Exit(1)
        
        # Look for agent files
        agents_dir = repo_path / ".github" / "agents"
        
        if not agents_dir.exists():
            console.print("[yellow]No .github/agents/ directory found[/yellow]")
            return
        
        agent_files = list(agents_dir.glob("*.md"))
        
        if output == GraphOutputFormat.tree:
            # Rich Tree visualization
            tree_view = Tree(":robot: Agent Structure")
            
            agents_node = tree_view.add(f"[cyan].github/agents/[/cyan] [dim]({len(agent_files)} agents)[/dim]")
            for agent_file in sorted(agent_files):
                agents_node.add(f"[magenta]{agent_file.name}[/magenta]")
            
            console.print(tree_view)
        
        else:
            # Graphviz generation
            if not GraphvizGenerator.check_available():
                console.print("[bold red]Error:[/bold red] graphviz library not installed")
                console.print("Install with: pip install graphviz>=0.20.3")
                raise typer.Exit(1)
            
            graph = GraphvizGenerator.create_digraph(
                "agent_structure",
                comment="Agent Structure Graph"
            )
            
            # Add agents directory node
            GraphvizGenerator.add_node(
                graph,
                node_id="agents_dir",
                label=".github/agents/",
                style_type="topic"
            )
            
            # Add agent file nodes
            for agent_file in agent_files:
                file_id = agent_file.stem.replace("-", "_")
                
                GraphvizGenerator.add_node(
                    graph,
                    node_id=file_id,
                    label=agent_file.name,
                    style_type="app",
                    shape="component"
                )
                
                GraphvizGenerator.add_edge(
                    graph,
                    src="agents_dir",
                    dst=file_id,
                    style_type="dependency"
                )
            
            # Render
            GraphvizGenerator.render(
                graph,
                format=output.value,
                output_path=output_file
            )
            
            if output_file:
                console.print(f"[green]Graph saved to:[/green] {output_file}")
    
    def relation(
        self,
        agent: Optional[str] = typer.Argument(None, help="Filter by specific agent name"),
        repo_path: Optional[Path] = typer.Option(None, "--repo", "-r", help="Repository path (default: current directory)"),
        output_file: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file path (default: agents-relation.puml or agents-relation-{agent}.puml)"),
        arrow_labels: bool = typer.Option(False, "--arrow-labels/--no-arrow-labels", help="Show labels on arrows (default: False)")
    ) -> None:
        """Show relationships between agents, prompts, knowledge, and docs.
        
        Parses frontmatter dependencies and References sections to map
        relationships between different document types. Outputs PlantUML format.
        
        If agent is specified, only shows relationships involving that agent.
        
        Relationships:
        - Prompts use agents (from frontmatter dependencies)
        - Agents refer to knowledge (from frontmatter and References sections)
        - Knowledge refers to docs (from References sections)
        
        Args:
            agent: Filter by specific agent name (optional)
            repo_path: Path to repository (default: current directory)
            output_file: Output file path (default: agents-relation.puml or agents-relation-{agent}.puml)
            arrow_labels: Show labels on arrows (default: False)
        """
        if repo_path is None:
            # Use PathResolver to find closest repo, fallback to cwd
            repo_path = PathResolver.get_repo_path() or Path.cwd()
        else:
            repo_path = repo_path.resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {repo_path}")
            raise typer.Exit(1)
        
        # Set default output path if not specified
        if output_file is None:
            if agent:
                output_file = repo_path / "docs" / "diagrams" / f"agents-relation-{agent}.puml"
            else:
                output_file = repo_path / "docs" / "diagrams" / "agents-relation.puml"
            output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize PlantUML generator
        puml = PlantUMLGenerator()
        md_parser = MarkdownASTParser()
        
        # Scan for document files
        agents_dir = repo_path / ".github" / "agents"
        prompts_dir = repo_path / ".github" / "prompts"
        skills_dir = repo_path / ".github" / "skills"  # Skills subdirectories with SKILL.md
        knowledge_dir = repo_path / "docs" / "knowledge"  # Knowledge files are in docs/knowledge/*.knowledge.md
        docs_dir = repo_path / "docs"
        
        # Helper to sanitize IDs
        def sanitize_id(name: str) -> str:
            """Convert name to valid PlantUML ID."""
            return name.replace("-", "_").replace(".", "_").replace(" ", "_")
        
        # Helper to extract references from markdown
        def extract_section_content(content: str, section_name: str) -> Optional[str]:
            """Extract content from a specific H2 section.
            
            Args:
                content: Full markdown content
                section_name: Name of the section (e.g., "Skills", "References")
                
            Returns:
                Content between the specified header and the next H2 header, or None if not found
            """
            import re
            # Emoji prefix pattern (handles both shortcodes and Unicode) - no ^ anchor for use in group
            emoji_pattern = r'(?:[\U0001F300-\U0001F9FF\U0001F600-\U0001F64F\U0001F680-\U0001F6FF\U00002600-\U000027BF\U0001F1E0-\U0001F1FF]+\s*|:[\w_+-]+:\s*)'
            
            # Match the section header (with optional emoji prefix)
            section_pattern = rf'^##\s+{emoji_pattern}?{re.escape(section_name)}\s*$'
            lines = content.split('\n')
            
            section_start = None
            for i, line in enumerate(lines):
                if re.match(section_pattern, line, re.IGNORECASE | re.UNICODE):
                    section_start = i + 1
                    break
            
            if section_start is None:
                return None
            
            # Find the end of this section (next H2 header or end of document)
            section_end = len(lines)
            for i in range(section_start, len(lines)):
                if lines[i].startswith('## '):
                    section_end = i
                    break
            
            return '\n'.join(lines[section_start:section_end])
        
        def extract_links_from_text(content: str, tokens: List) -> List[str]:
            """Extract all markdown links from any text content.
            
            Args:
                content: Markdown text content
                tokens: Parsed markdown tokens
                
            Returns:
                List of link hrefs found in the content
            """
            links = []
            for token in tokens:
                # Extract links from inline tokens
                if token.type == "inline":
                    for child in token.children or []:
                        if child.type == "link_open":
                            href = child.attrGet("href")
                            if href:
                                links.append(href)
            return links
        
        def extract_references(content: str, tokens: List) -> List[str]:
            """Extract links and file references from References section."""
            references = []
            in_references = False
            
            for i, token in enumerate(tokens):
                # Check for References header
                if token.type == "heading_open" and token.tag == "h2":
                    # Get next token which should be inline with heading text
                    if i + 1 < len(tokens) and tokens[i + 1].type == "inline":
                        header_text = tokens[i + 1].content.strip()
                        # Remove emoji prefix if present (handles both shortcodes and Unicode)
                        # Strip emoji characters and shortcodes from start
                        import re
                        header_text = re.sub(r'^[\U0001F300-\U0001F9FF\U0001F600-\U0001F64F\U0001F680-\U0001F6FF\U00002600-\U000027BF\U0001F1E0-\U0001F1FF]+\s*', '', header_text)
                        header_text = re.sub(r'^:[\w_+-]+:\s*', '', header_text)
                        if header_text == "References" or header_text == "Related Topics":
                            in_references = True
                        else:
                            in_references = False
                
                # Extract links and inline code when in References section
                if in_references and token.type == "inline":
                    # Extract markdown links
                    for child in token.children or []:
                        if child.type == "link_open":
                            href = child.attrGet("href")
                            if href:
                                references.append(href)
                        # Extract inline code that looks like file references
                        elif child.type == "code_inline":
                            code_content = child.content
                            if code_content.endswith(".md") or "knowledge" in code_content:
                                references.append(code_content)
            
            return references
        
        # PHASE 1: Create all components first
        # =====================================
        
        # Parse agents
        agent_files = []
        if agents_dir.exists():
            for agent_file in agents_dir.glob("*.md"):
                try:
                    content = agent_file.read_text(encoding="utf-8")
                    parse_result = FrontmatterParser.extract(content)
                    
                    if parse_result and parse_result.metadata:
                        agent_name = parse_result.metadata.get("name", agent_file.stem)
                        agent_id = sanitize_id(agent_name)
                        puml.add_component(agent_id, agent_name, "agent")
                        agent_files.append((agent_file, parse_result))
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Failed to parse {agent_file.name}: {e}")
        
        # Parse prompts
        prompt_files = []
        if prompts_dir.exists():
            for prompt_file in prompts_dir.glob("*.md"):
                try:
                    content = prompt_file.read_text(encoding="utf-8")
                    parse_result = FrontmatterParser.extract(content)
                    
                    if parse_result and parse_result.metadata:
                        prompt_name = parse_result.metadata.get("name", prompt_file.stem)
                        prompt_id = sanitize_id(prompt_name)
                        puml.add_component(prompt_id, prompt_name, "prompt")
                        prompt_files.append((prompt_file, parse_result))
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Failed to parse {prompt_file.name}: {e}")
        
        # Parse skills (subdirectories with SKILL.md files)
        skill_files = []
        if skills_dir.exists():
            for skill_dir in skills_dir.iterdir():
                if not skill_dir.is_dir():
                    continue
                
                skill_file = skill_dir / "SKILL.md"
                if skill_file.exists():
                    try:
                        content = skill_file.read_text(encoding="utf-8")
                        parse_result = FrontmatterParser.extract(content)
                        
                        if parse_result and parse_result.metadata:
                            skill_name = parse_result.metadata.get("name", skill_dir.name)
                            skill_id = sanitize_id(skill_name)
                            puml.add_component(skill_id, skill_name, "skill")
                            skill_files.append((skill_file, parse_result, content))
                    except Exception as e:
                        console.print(f"[yellow]Warning:[/yellow] Failed to parse {skill_file}: {e}")
        
        # Parse knowledge (*.knowledge.md files in docs/knowledge/)
        knowledge_files = []
        if knowledge_dir.exists():
            for knowledge_file in knowledge_dir.glob("*.knowledge.md"):
                try:
                    content = knowledge_file.read_text(encoding="utf-8")
                    parse_result = FrontmatterParser.extract(content)
                    
                    knowledge_name = knowledge_file.stem
                    if parse_result and parse_result.metadata:
                        knowledge_name = parse_result.metadata.get("name", knowledge_name)
                    
                    knowledge_id = sanitize_id(knowledge_name)
                    puml.add_component(knowledge_id, knowledge_name, "knowledge")
                    knowledge_files.append((knowledge_file, parse_result, content))
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Failed to parse {knowledge_file.name}: {e}")
        
        # Parse docs (exclude *.knowledge.md files)
        if docs_dir.exists():
            for doc_file in docs_dir.glob("**/*.md"):
                # Skip knowledge files (already processed above)
                if ".knowledge" in doc_file.stem:
                    continue
                try:
                    doc_name = doc_file.stem
                    doc_id = sanitize_id(doc_name)
                    puml.add_component(doc_id, doc_name, "doc")
                except Exception as e:
                    console.print(f"[yellow]Warning:[/yellow] Failed to process {doc_file.name}: {e}")
        
        # Also scan root directory for markdown files (README.md, CONTRIBUTING.md, etc.)
        for doc_file in repo_path.glob("*.md"):
            try:
                doc_name = doc_file.stem
                doc_id = sanitize_id(doc_name)
                puml.add_component(doc_id, doc_name, "doc")
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Failed to process {doc_file.name}: {e}")
        
        # PHASE 2: Add all relationships
        # ===============================
        
        # Agent relationships
        for agent_file, parse_result in agent_files:
            try:
                agent_id = sanitize_id(parse_result.metadata.get("name", agent_file.stem))
                
                # Parse Skills section to find skill references (agent→skill)
                skills_content = extract_section_content(parse_result.body, "Skills")
                if skills_content:
                    tokens = md_parser.parse(skills_content)
                    skill_refs = extract_links_from_text(skills_content, tokens)
                    for ref in skill_refs:
                        # Extract skill directory name from path
                        ref_path = Path(ref)
                        # Check if path contains 'skills' directory
                        if "skills" in ref_path.parts:
                            try:
                                skills_idx = ref_path.parts.index("skills")
                                if skills_idx + 1 < len(ref_path.parts):
                                    skill_name = ref_path.parts[skills_idx + 1]
                                    skill_id = sanitize_id(skill_name)
                                    puml.add_relationship(agent_id, skill_id)
                            except (ValueError, IndexError):
                                pass
                
                # Parse References section
                refs = extract_references(parse_result.body, md_parser.parse(parse_result.body))
                for ref in refs:
                    ref_name = Path(ref).stem
                    # Strip .knowledge suffix if present
                    if ref_name.endswith(".knowledge"):
                        ref_name = ref_name.replace(".knowledge", "")
                    ref_id = sanitize_id(ref_name)
                    puml.add_relationship(agent_id, ref_id)
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Failed to process {agent_file.name} relationships: {e}")
        
        # Prompt relationships
        for prompt_file, parse_result in prompt_files:
            try:
                prompt_id = sanitize_id(parse_result.metadata.get("name", prompt_file.stem))
                
                # Add direct agent relationship from frontmatter 'agent' field (legacy)
                prompt_agent = parse_result.metadata.get("agent")
                if prompt_agent:
                    agent_id = sanitize_id(prompt_agent)
                    puml.add_relationship(prompt_id, agent_id)
                
                # Add skills relationships from frontmatter 'skills' field (new pattern)
                skills = parse_result.metadata.get("skills", [])
                if isinstance(skills, str):
                    skills = [skills]  # Convert single skill to list
                for skill_name in skills:
                    skill_id = sanitize_id(skill_name)
                    puml.add_relationship(prompt_id, skill_id)
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Failed to process {prompt_file.name} relationships: {e}")
        
        # NOTE: Skills → Agents relationship removed - now using Agent → Skills via "Skills" typed header
        # Skills parse References section to link to Knowledge, not to Agents
        # Agents now reference Skills in their "Skills" typed header section
        
        # (Commented out old Skills → Agents logic)
        # for skill_file, parse_result, content in skill_files:
        #     try:
        #         skill_id = sanitize_id(parse_result.metadata.get("name", skill_file.parent.name))
        #         
        #         # Method 1: Check frontmatter for agent/agents field
        #         agent = parse_result.metadata.get("agent")
        #         agents = parse_result.metadata.get("agents", [])
        #         
        #         if agent:
        #             agent_id = sanitize_id(agent)
        #             puml.add_relationship(skill_id, agent_id)
        #         
        #         if isinstance(agents, str):
        #             agents = [agents]
        #         for agent_name in agents:
        #             agent_id = sanitize_id(agent_name)
        #             puml.add_relationship(skill_id, agent_id)
        #         
        #         # Method 2: Parse instructions body for agent references
        #         # Look for agent mentions in text like "use agent-name" or references to .agent.md files
        #         tokens = md_parser.parse(content)
        #         refs = extract_references(content, tokens)
        #         for ref in refs:
        #             ref_name = Path(ref).stem
        #             # Check if reference is to an agent file
        #             if ".agent" in ref_name or ref in [agent_file.stem for agent_file, _ in agent_files]:
        #                 ref_id = sanitize_id(ref_name.replace(".agent", ""))
        #                 puml.add_relationship(skill_id, ref_id)
        #     except Exception as e:
        #         console.print(f"[yellow]Warning:[/yellow] Failed to process {skill_file} relationships: {e}")
        
        # Skills → References relationships (parse References section)
        for skill_file, parse_result, content in skill_files:
            try:
                skill_id = sanitize_id(parse_result.metadata.get("name", skill_file.parent.name))
                
                # Parse References section
                tokens = md_parser.parse(content)
                refs = extract_references(content, tokens)
                for ref in refs:
                    ref_path = Path(ref)
                    ref_name = ref_path.stem
                    
                    # Strip .knowledge suffix for knowledge files
                    if ref_name.endswith(".knowledge"):
                        ref_name = ref_name.replace(".knowledge", "")
                    
                    ref_id = sanitize_id(ref_name)
                    puml.add_relationship(skill_id, ref_id)
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Failed to process {skill_file} relationships: {e}")
        
        # Knowledge relationships
        for knowledge_file, parse_result, content in knowledge_files:
            try:
                knowledge_name = knowledge_file.stem
                if parse_result and parse_result.metadata:
                    knowledge_name = parse_result.metadata.get("name", knowledge_name)
                knowledge_id = sanitize_id(knowledge_name)
                
                # Parse References section
                content_to_parse = parse_result.body if (parse_result and parse_result.metadata) else content
                tokens = md_parser.parse(content_to_parse)
                refs = extract_references(content_to_parse, tokens)
                for ref in refs:
                    # Extract filename stem (handles both 'path/file.md' and 'file.md')
                    ref_name = Path(ref).stem
                    # Strip .knowledge suffix for knowledge references
                    if ref_name.endswith(".knowledge"):
                        ref_name = ref_name.replace(".knowledge", "")
                    ref_id = sanitize_id(ref_name)
                    puml.add_relationship(knowledge_id, ref_id)
            except Exception as e:
                console.print(f"[yellow]Warning:[/yellow] Failed to process {knowledge_file.name} relationships: {e}")
        
        # Filter by agent if specified
        if agent:
            agent_id = sanitize_id(agent)
            
            # Check if agent exists
            if agent_id not in puml.component_ids:
                console.print(f"[bold red]Error:[/bold red] Agent '{agent}' not found")
                console.print(f"[yellow]Available agents:[/yellow]")
                for comp_id, name, comp_type in sorted(puml.components):
                    if comp_type == "agent":
                        console.print(f"  - {name}")
                raise typer.Exit(1)
            
            # Build set of related component IDs using iterative traversal
            related_ids = {agent_id}
            
            # Find all components that reference this agent (upstream: prompts → agent)
            for src_id, dst_id, _ in puml.relationships:
                if dst_id == agent_id:
                    related_ids.add(src_id)
            
            # Find all components this agent references and traverse downstream
            # agent → skills → knowledge → docs
            to_process = {agent_id}
            processed = set()
            
            while to_process:
                current_id = to_process.pop()
                if current_id in processed:
                    continue
                processed.add(current_id)
                
                # Find all targets this component references
                for src_id, dst_id, _ in puml.relationships:
                    if src_id == current_id and dst_id not in related_ids:
                        related_ids.add(dst_id)
                        to_process.add(dst_id)
            
            # Filter components
            puml.components = {
                (comp_id, name, comp_type)
                for comp_id, name, comp_type in puml.components
                if comp_id in related_ids
            }
            
            # Filter relationships
            puml.relationships = {
                (src_id, dst_id, label)
                for src_id, dst_id, label in puml.relationships
                if src_id in related_ids and dst_id in related_ids
            }
            
            # Update component_ids set
            puml.component_ids = related_ids
        
        # Render PlantUML
        puml.render(output_path=output_file, show_labels=arrow_labels)
        
        if output_file:
            console.print(f"[green]Graph saved to:[/green] {output_file}")


# ============================================================================
# Main Graph Command Group
# ============================================================================

class Graph(typer.Typer):
    """Visual graph generation for organization analytics.
    
    Three-level structure: cmr utils graph {object} {type}
    Objects: template, repo, docs, agents
    Each object has specific graph types available.
    """
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        
        # Register object subgroups
        self.add_typer(
            TemplateGraph(
                name="template",
                help="Template-related graph visualizations"
            ),
            name="template"
        )
        self.add_typer(
            RepoGraph(
                name="repo",
                help="Repository-related graph visualizations"
            ),
            name="repo"
        )
        self.add_typer(
            DocsGraph(
                name="docs",
                help="Documentation-related graph visualizations"
            ),
            name="docs"
        )
        self.add_typer(
            AgentsGraph(
                name="agents",
                help="Agent-related graph visualizations"
            ),
            name="agents"
        )


# ============================================================================
# Module Export
# ============================================================================

# Create instance for CLI registration
graph = Graph(
    name="graph",
    invoke_without_command=True,
    no_args_is_help=True,
    help="Visual graph generation"
)
