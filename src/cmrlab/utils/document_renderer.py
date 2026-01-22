"""Rich table rendering for document lists and details.

Provides unified formatting for agents, prompts, and knowledge documents
using Rich library. Consolidates table creation logic from command modules.
"""

import json
from typing import Dict, Optional

from rich.table import Table

from cmrlab.types.agents import BaseDocument, DocumentStatus
from cmrlab.utils.console import console


class DocumentRenderer:
    """Renders document information as Rich tables or JSON.
    
    Static methods for consistent formatting across all document types
    (agents, prompts, knowledge).
    """
    
    @staticmethod
    def render_list_table(
        org_docs: Dict[str, BaseDocument],
        repo_docs: Dict[str, BaseDocument],
        title: str,
        document_type: str,
        format: str = "table"
    ) -> None:
        """Render list of documents with status comparison.
        
        Args:
            org_docs: Documents from organization defaults
            repo_docs: Documents from repository
            title: Table title
            document_type: Document type name (e.g., "agents", "prompts")
            format: Output format ("table" or "json")
        """
        if format == "json":
            DocumentRenderer._render_list_json(org_docs, repo_docs)
            return
        
        # Get all unique document names
        all_names = sorted(set(org_docs.keys()) | set(repo_docs.keys()))
        
        if not all_names:
            console.print(f"[yellow]No {document_type} found[/yellow]")
            return
        
        # Create table
        table = Table(title=title, show_header=True, header_style="bold cyan")
        table.add_column("Name", style="white", no_wrap=False)
        table.add_column("Status", justify="center")
        table.add_column("Description", style="dim", no_wrap=False)
        
        # Add rows
        for name in all_names:
            org_doc = org_docs.get(name)
            repo_doc = repo_docs.get(name)
            
            # Determine status
            status = DocumentRenderer._determine_status(org_doc, repo_doc)
            status_display = DocumentRenderer.format_status(status)
            
            # Get description (prefer repo, fallback to org)
            description = ""
            if repo_doc:
                description = repo_doc.frontmatter.description or ""
            elif org_doc:
                description = org_doc.frontmatter.description or ""
            
            # Truncate long descriptions
            if len(description) > 60:
                description = description[:57] + "..."
            
            table.add_row(
                name,
                status_display,
                description
            )
        
        console.print(table)
        console.print(f"\n[dim]Total: {len(all_names)} {document_type}[/dim]")
    
    @staticmethod
    def render_document_details(doc: BaseDocument, title: str) -> None:
        """Render detailed document information.
        
        Args:
            doc: Document to display
            title: Display title
        """
        console.print(f"\n[bold cyan]{title}[/bold cyan]")
        console.print("=" * 60)
        
        # Frontmatter
        console.print("\n[bold]Frontmatter:[/bold]")
        console.print(f"  Name: {doc.frontmatter.name}")
        console.print(f"  Description: {doc.frontmatter.description or 'N/A'}")
        
        if hasattr(doc.frontmatter, 'author') and doc.frontmatter.author:
            console.print(f"  Author: {doc.frontmatter.author}")
        
        if hasattr(doc.frontmatter, 'tags') and doc.frontmatter.tags:
            console.print(f"  Tags: {', '.join(doc.frontmatter.tags)}")
        
        # File info
        console.print(f"\n[bold]File:[/bold] {doc.file_path}")
        
        # Content preview
        lines = doc.content.split('\n')
        preview_lines = lines[:10]
        
        console.print("\n[bold]Content Preview:[/bold]")
        for line in preview_lines:
            console.print(f"  {line}")
        
        if len(lines) > 10:
            console.print(f"  [dim]... ({len(lines) - 10} more lines)[/dim]")
        
        console.print("\n" + "=" * 60 + "\n")
    
    @staticmethod
    def format_status(status: DocumentStatus) -> str:
        """Format document status with color and emoji.
        
        Args:
            status: DocumentStatus enum value
            
        Returns:
            Formatted status string with Rich markup
        """
        status_map = {
            DocumentStatus.AVAILABLE: "[green]:check_mark: Available[/green]",
            DocumentStatus.INSTALLED: "[blue]:package: Installed[/blue]",
            DocumentStatus.OUTDATED: "[yellow]:warning: Outdated[/yellow]",
            DocumentStatus.CUSTOMIZED: "[magenta]:wrench: Customized[/magenta]",
            DocumentStatus.LOCAL: "[cyan]:house: Local[/cyan]",
        }
        return status_map.get(status, "[dim]Unknown[/dim]")
    
    @staticmethod
    def _render_list_json(
        org_docs: Dict[str, BaseDocument],
        repo_docs: Dict[str, BaseDocument]
    ) -> None:
        """Render document list as JSON.
        
        Args:
            org_docs: Documents from organization defaults
            repo_docs: Documents from repository
        """
        all_names = sorted(set(org_docs.keys()) | set(repo_docs.keys()))
        
        result = []
        for name in all_names:
            org_doc = org_docs.get(name)
            repo_doc = repo_docs.get(name)
            
            status = DocumentRenderer._determine_status(org_doc, repo_doc)
            
            entry = {
                "name": name,
                "status": status.value,
                "description": (
                    repo_doc.frontmatter.description if repo_doc
                    else org_doc.frontmatter.description if org_doc
                    else None
                )
            }
            result.append(entry)
        
        console.print(json.dumps(result, indent=2))
    
    @staticmethod
    def _determine_status(
        org_doc: Optional[BaseDocument],
        repo_doc: Optional[BaseDocument]
    ) -> DocumentStatus:
        """Determine document status from org and repo versions.
        
        Args:
            org_doc: Document from organization defaults (or None)
            repo_doc: Document from repository (or None)
            
        Returns:
            DocumentStatus enum value
        """
        # No repo doc = available for install
        if not repo_doc:
            return DocumentStatus.AVAILABLE
        
        # Repo doc but no org doc = local only
        if not org_doc:
            return DocumentStatus.LOCAL
        
        # Check if customized (content differs)
        if org_doc.content != repo_doc.content:
            return DocumentStatus.CUSTOMIZED
        
        return DocumentStatus.INSTALLED

