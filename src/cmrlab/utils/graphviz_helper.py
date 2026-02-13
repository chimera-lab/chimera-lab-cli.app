"""Graphviz generation utilities for creating DOT graphs.

Centralized utilities for generating Graphviz graphs with consistent styling
and rendering options. Supports DOT source generation and rendering to
PNG, SVG, and other formats.
"""

from pathlib import Path
from typing import Optional, Dict, Any
import sys
import graphviz


# ============================================================================
# Graph Styling Constants
# ============================================================================

# Node styles by repository type
NODE_STYLES = {
    "template": {
        "shape": "box",
        "style": "filled,rounded",
        "fillcolor": "#E3F2FD",
        "color": "#1976D2",
        "fontcolor": "#0D47A1"
    },
    "topic": {
        "shape": "box",
        "style": "filled,rounded",
        "fillcolor": "#E0F7FA",
        "color": "#00ACC1",
        "fontcolor": "#006064"
    },
    "project": {
        "shape": "box",
        "style": "filled,rounded",
        "fillcolor": "#E8F5E9",
        "color": "#43A047",
        "fontcolor": "#1B5E20"
    },
    "app": {
        "shape": "box",
        "style": "filled,rounded",
        "fillcolor": "#F3E5F5",
        "color": "#8E24AA",
        "fontcolor": "#4A148C"
    },
    "package": {
        "shape": "box",
        "style": "filled,rounded",
        "fillcolor": "#FFF3E0",
        "color": "#FB8C00",
        "fontcolor": "#E65100"
    },
    "default": {
        "shape": "box",
        "style": "filled,rounded",
        "fillcolor": "#F5F5F5",
        "color": "#757575",
        "fontcolor": "#212121"
    }
}

# Edge styles by relationship type
EDGE_STYLES = {
    "hierarchy": {
        "color": "#757575",
        "style": "solid",
        "arrowhead": "normal"
    },
    "template": {
        "color": "#1976D2",
        "style": "dashed",
        "arrowhead": "open"
    },
    "dependency": {
        "color": "#43A047",
        "style": "solid",
        "arrowhead": "vee"
    }
}

# Default graph attributes
GRAPH_ATTRS = {
    "rankdir": "TB",  # Top to bottom
    "fontname": "Arial",
    "fontsize": "12",
    "nodesep": "0.5",
    "ranksep": "0.75",
    "bgcolor": "transparent"
}

NODE_ATTRS = {
    "fontname": "Arial",
    "fontsize": "11",
    "height": "0.5",
    "margin": "0.2,0.1"
}

EDGE_ATTRS = {
    "fontname": "Arial",
    "fontsize": "10"
}


# ============================================================================
# GraphvizGenerator Class
# ============================================================================

class GraphvizGenerator:
    """Centralized Graphviz graph generation and rendering."""
    
    @staticmethod
    def check_available() -> bool:
        """Check if graphviz is available.
        
        Returns:
            True if graphviz library is installed
        """
        return True
    
    @staticmethod
    def create_digraph(
        name: str,
        comment: Optional[str] = None,
        graph_attrs: Optional[Dict[str, str]] = None,
        node_attrs: Optional[Dict[str, str]] = None,
        edge_attrs: Optional[Dict[str, str]] = None
    ) -> Any:
        """Create a new directed graph.
        
        Args:
            name: Graph name
            comment: Optional comment for the graph
            graph_attrs: Graph-level attributes (overrides defaults)
            node_attrs: Default node attributes (overrides defaults)
            edge_attrs: Default edge attributes (overrides defaults)
            
        Returns:
            graphviz.Digraph instance
        """
        # Merge with default attributes
        final_graph_attrs = {**GRAPH_ATTRS, **(graph_attrs or {})}
        final_node_attrs = {**NODE_ATTRS, **(node_attrs or {})}
        final_edge_attrs = {**EDGE_ATTRS, **(edge_attrs or {})}
        
        graph = graphviz.Digraph(
            name=name,
            comment=comment,
            graph_attr=final_graph_attrs,
            node_attr=final_node_attrs,
            edge_attr=final_edge_attrs
        )
        
        return graph
    
    @staticmethod
    def add_node(
        graph: Any,
        node_id: str,
        label: Optional[str] = None,
        style_type: str = "default",
        **attrs: str
    ) -> None:
        """Add a styled node to the graph.
        
        Args:
            graph: graphviz.Digraph instance
            node_id: Unique node identifier
            label: Node label (defaults to node_id)
            style_type: Style type from NODE_STYLES (template, topic, project, etc.)
            **attrs: Additional node attributes
        """
        if label is None:
            label = node_id
        
        # Get base style
        node_style = NODE_STYLES.get(style_type, NODE_STYLES["default"]).copy()
        
        # Override with custom attributes
        node_style.update(attrs)
        
        graph.node(node_id, label=label, **node_style)
    
    @staticmethod
    def add_edge(
        graph: Any,
        src: str,
        dst: str,
        label: Optional[str] = None,
        style_type: str = "hierarchy",
        **attrs: str
    ) -> None:
        """Add a styled edge to the graph.
        
        Args:
            graph: graphviz.Digraph instance
            src: Source node ID
            dst: Destination node ID
            label: Edge label
            style_type: Style type from EDGE_STYLES (hierarchy, template, dependency)
            **attrs: Additional edge attributes
        """
        # Get base style
        edge_style = EDGE_STYLES.get(style_type, EDGE_STYLES["hierarchy"]).copy()
        
        # Override with custom attributes
        edge_style.update(attrs)
        
        if label:
            edge_style["label"] = label
        
        graph.edge(src, dst, **edge_style)
    
    @staticmethod
    def to_dot_string(graph: Any) -> str:
        """Export graph to DOT source string.
        
        Args:
            graph: graphviz.Digraph instance
            
        Returns:
            DOT source code as string
        """
        return graph.source
    
    @staticmethod
    def render(
        graph: Any,
        format: str = "png",
        output_path: Optional[Path] = None,
        view: bool = False,
        cleanup: bool = True
    ) -> Optional[Path]:
        """Render graph to file or stdout.
        
        Args:
            graph: graphviz.Digraph instance
            format: Output format (png, svg, pdf, dot, etc.)
            output_path: Output file path (None for stdout)
            view: Open the rendered file with default viewer
            cleanup: Remove intermediate DOT file after rendering
            
        Returns:
            Path to rendered file, or None if output to stdout
        """
        if format == "dot":
            # Just output DOT source
            dot_source = GraphvizGenerator.to_dot_string(graph)
            if output_path:
                output_path.write_text(dot_source)
                return output_path
            else:
                sys.stdout.write(dot_source)
                return None
        
        # Render to image format
        if output_path:
            # Remove extension if present (graphviz adds it)
            filename = str(output_path.with_suffix(''))
            directory = str(output_path.parent)
            
            graph.render(
                filename=filename,
                directory=directory,
                format=format,
                view=view,
                cleanup=cleanup
            )
            
            return output_path.parent / f"{output_path.stem}.{format}"
        else:
            # Render to pipe and output to stdout
            rendered = graph.pipe(format=format)
            sys.stdout.buffer.write(rendered)
            return None
    
    @staticmethod
    def get_repo_style_type(template: str) -> str:
        """Determine style type based on repository template.
        
        Args:
            template: Repository template name
            
        Returns:
            Style type (template, topic, project, app, package, default)
        """
        if not template:
            return "default"
        
        template_lower = template.lower()
        
        if "template" in template_lower:
            return "template"
        elif "topic" in template_lower:
            return "topic"
        elif "project" in template_lower:
            return "project"
        elif "app" in template_lower:
            return "app"
        elif "package" in template_lower:
            return "package"
        else:
            return "default"
