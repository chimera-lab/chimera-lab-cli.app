"""PlantUML generation utilities for creating relationship diagrams.

Centralized utilities for generating PlantUML diagrams with consistent styling
and formatting. Supports component diagrams for document relationships.
"""

from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional
import sys


class PlantUMLGenerator:
    """Centralized PlantUML diagram generation."""
    
    def __init__(self):
        """Initialize PlantUML generator."""
        self.components: Set[Tuple[str, str, str]] = set()  # (id, name, type)
        self.relationships: Set[Tuple[str, str, str]] = set()  # (src, dst, label)
        self.component_ids: Set[str] = set()  # Track all component IDs
        self.component_types: Dict[str, str] = {}  # Map component_id -> type
        self.component_names: Dict[str, str] = {}  # Map component_id -> name
        
    def add_component(self, component_id: str, name: str, component_type: str) -> None:
        """Add a component to the diagram.
        
        Args:
            component_id: Unique identifier
            name: Display name
            component_type: Type (agent, prompt, knowledge, doc)
        """
        self.components.add((component_id, name, component_type))
        self.component_ids.add(component_id)
        self.component_types[component_id] = component_type
        self.component_names[component_id] = name
    
    def add_relationship(self, src_id: str, dst_id: str, label: str = "") -> None:
        """Add a relationship between components.
        
        Only adds the relationship if both source and destination components exist.
        If no label provided, uses "{origin} {destiny}" format as default.
        
        Args:
            src_id: Source component ID
            dst_id: Destination component ID
            label: Relationship label (default: "{origin} {destiny}")
        """
        # Only add relationship if both components exist
        if src_id in self.component_ids and dst_id in self.component_ids:
            # Use "{origin} {destiny}" format as default label if no label provided
            if not label:
                src_name = self.component_names.get(src_id, src_id)
                dst_name = self.component_names.get(dst_id, dst_id)
                label = f"{src_name} {dst_name}"
            self.relationships.add((src_id, dst_id, label))
    
    def generate(self, title: str = "Document Relationships", show_labels: bool = True) -> str:
        """Generate PlantUML source code.
        
        Args:
            title: Diagram title
            show_labels: Whether to show labels on arrows (default: True)
            
        Returns:
            PlantUML source code as string
        """
        lines = [
            "@startuml",
            f"title {title}",
            "",
        ]
        
        # Add ortho line type when labels are hidden for cleaner layout
        if not show_labels:
            lines.append("skinparam linetype ortho")
            lines.append("")
        
        lines.extend([
            "' Primary and Secondary Color Scheme with High Contrast",
            "!define AGENT_COLOR #BBDEFB",
            "!define PROMPT_COLOR #E1BEE7",
            "!define SKILL_COLOR #FFE0B2",
            "!define KNOWLEDGE_COLOR #C8E6C9",
            "!define DOC_COLOR #FFCDD2",
            "",
            "!define AGENT_ARROW #1976D2",
            "!define PROMPT_ARROW #7B1FA2",
            "!define SKILL_ARROW #F57C00",
            "!define KNOWLEDGE_ARROW #388E3C",
            "!define DOC_ARROW #D32F2F",
            "",
            "skinparam component {",
            "  BorderColor #424242",
            "  FontName Arial",
            "  FontSize 11",
            "}",
            "",
            "skinparam package {",
            "  BackgroundColor<<agents>> #BBDEFB",
            "  BackgroundColor<<prompts>> #E1BEE7",
            "  BackgroundColor<<skills>> #FFE0B2",
            "  BackgroundColor<<knowledge>> #C8E6C9",
            "  BackgroundColor<<docs>> #FFCDD2",
            "  BorderColor #616161",
            "  FontStyle bold",
            "}",
            ""
        ])
        
        # Group components by type
        agents: List[Tuple[str, str]] = []
        prompts: List[Tuple[str, str]] = []
        skills: List[Tuple[str, str]] = []
        knowledge: List[Tuple[str, str]] = []
        docs: List[Tuple[str, str]] = []
        
        for comp_id, name, comp_type in sorted(self.components):
            if comp_type == "agent":
                agents.append((comp_id, name))
            elif comp_type == "prompt":
                prompts.append((comp_id, name))
            elif comp_type == "skill":
                skills.append((comp_id, name))
            elif comp_type == "knowledge":
                knowledge.append((comp_id, name))
            elif comp_type == "doc":
                docs.append((comp_id, name))
        
        # Add agents package
        if agents:
            lines.append("package \"Agents\" <<agents>> {")
            for comp_id, name in agents:
                lines.append(f"  component \"{name}\" as {comp_id} AGENT_COLOR")
            lines.append("}")
            lines.append("")
        
        # Add prompts package
        if prompts:
            lines.append("package \"Prompts\" <<prompts>> {")
            for comp_id, name in prompts:
                lines.append(f"  component \"{name}\" as {comp_id} PROMPT_COLOR")
            lines.append("}")
            lines.append("")
        
        # Add skills package
        if skills:
            lines.append("package \"Skills\" <<skills>> {")
            for comp_id, name in skills:
                lines.append(f"  component \"{name}\" as {comp_id} SKILL_COLOR")
            lines.append("}")
            lines.append("")
        
        # Add knowledge package
        if knowledge:
            lines.append("package \"Knowledge\" <<knowledge>> {")
            for comp_id, name in knowledge:
                lines.append(f"  component \"{name}\" as {comp_id} KNOWLEDGE_COLOR")
            lines.append("}")
            lines.append("")
        
        # Add docs package
        if docs:
            lines.append("package \"Documentation\" <<docs>> {")
            for comp_id, name in docs:
                lines.append(f"  component \"{name}\" as {comp_id} DOC_COLOR")
            lines.append("}")
            lines.append("")
        
        # Add relationships with colored arrows based on origin
        if self.relationships:
            lines.append("' Relationships")
            # Group relationships by source type for colored arrows
            type_to_color = {
                "agent": "AGENT_ARROW",
                "prompt": "PROMPT_ARROW",
                "skill": "SKILL_ARROW",
                "knowledge": "KNOWLEDGE_ARROW",
                "doc": "DOC_ARROW"
            }
            
            for src_id, dst_id, label in sorted(self.relationships):
                src_type = self.component_types.get(src_id, "agent")
                arrow_color = type_to_color.get(src_type, "AGENT_ARROW")
                if show_labels and label:
                    lines.append(f"{src_id} -[{arrow_color}]-> {dst_id} : {label}")
                else:
                    lines.append(f"{src_id} -[{arrow_color}]-> {dst_id}")
            lines.append("")
        
        lines.append("@enduml")
        
        return "\n".join(lines)
    
    def render(self, output_path: Optional[Path] = None, show_labels: bool = True) -> None:
        """Render PlantUML to file or stdout.
        
        Args:
            output_path: Output file path (None for stdout)
            show_labels: Whether to show labels on arrows (default: True)
        """
        source = self.generate(show_labels=show_labels)
        
        if output_path:
            output_path.write_text(source)
        else:
            sys.stdout.write(source)
            sys.stdout.write("\n")
