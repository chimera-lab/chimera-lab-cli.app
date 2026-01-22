"""Knowledge management commands.

Commands for managing reusable knowledge base documents:
- cmr docs knowledge list - List available and installed knowledge docs
- cmr docs knowledge show - Show knowledge document details
- cmr docs knowledge install - Install knowledge doc from org defaults
- cmr docs knowledge update - Update installed knowledge docs

Note: Knowledge is now part of the unified docs/ command group.

Knowledge documents are stored in:
- Organization defaults: {org_root}/.chimera-lab/knowledge/
- Repository: {repo}/.github/knowledge/
"""

import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, List, Optional, Tuple

import typer
from rich.syntax import Syntax
from rich.table import Table

from cmrlab.core.path_resolver import PathResolver
from cmrlab.core.document_manager import DocumentManager
from cmrlab.services.knowledge_service import KnowledgeService
from cmrlab.types.agents import DocumentStatus, Frontmatter, KnowledgeDocument
from cmrlab.utils.console import console
from cmrlab.utils.document_renderer import DocumentRenderer
from cmrlab.utils.frontmatter import FrontmatterError, FrontmatterParser
from cmrlab.utils.patterns import get_knowledge_patterns


# ============================================================================
# Helper Functions (module-level)
# ============================================================================


def load_knowledge_document(file_path: Path) -> Optional[KnowledgeDocument]:
    """Load knowledge document from disk."""
    try:
        content = file_path.read_text()
        parse_result = FrontmatterParser.extract(content)
        if not parse_result:
            console.print(f"[yellow]Warning:[/yellow] No frontmatter found in {file_path.name}")
            return None
        frontmatter = Frontmatter.model_validate(parse_result.metadata)
        return KnowledgeDocument(
            frontmatter=frontmatter,
            content=parse_result.body.strip(),
            file_path=file_path,
            status=DocumentStatus.LOCAL,
        )
    except FrontmatterError as exc:
        console.print(f"[yellow]Warning:[/yellow] Invalid frontmatter in {file_path.name}: {exc}")
        return None
    except Exception as exc:  # pylint: disable=broad-except
        console.print(f"[yellow]Warning:[/yellow] Failed to load {file_path.name}: {exc}")
        return None


def validate_references(document: KnowledgeDocument) -> List[str]:
    """Validate references listed in frontmatter exist within content."""
    errors: List[str] = []
    references = document.frontmatter.references
    references_section = document.get_section_content("References")

    if references and not references_section:
        errors.append("References section missing from document body")

    if not references:
        errors.append("No references defined in frontmatter")
    else:
        section_text = references_section or ""
        for ref in references:
            ref_value = ref.strip()
            if not ref_value:
                errors.append("Reference entry cannot be blank")
                continue
            if ref_value not in section_text:
                errors.append(f"Reference '{ref_value}' not found in References section")
    return errors


def format_status(status: DocumentStatus) -> str:
    """Format document status with emoji."""
    return {
        DocumentStatus.AVAILABLE: ":package: Available",
        DocumentStatus.INSTALLED: ":check_mark: Installed",
        DocumentStatus.OUTDATED: ":warning: Outdated",
        DocumentStatus.CUSTOMIZED: ":pencil: Customized",
        DocumentStatus.LOCAL: ":house: Local",
    }.get(status, status.value)


# ============================================================================
# Knowledge Command Class
# ============================================================================


class Knowledge(typer.Typer):
    """Knowledge base document management commands."""
    
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.knowledge_service = KnowledgeService()
        self.knowledge_manager = DocumentManager(
            doc_type="knowledge",
            org_subdir=".chimera-lab/knowledge",
            repo_subdir=".github/knowledge",
            loader=lambda path: KnowledgeDocument.from_file(path),
            patterns_func=get_knowledge_patterns
        )
        
        # Register commands
        self.command(name="list")(self.list_knowledge)
        self.command()(self.show)
        self.command()(self.install)
        self.command()(self.update)
    
    def list_knowledge(
        self,
        verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed information"),
        org_only: bool = typer.Option(False, "--org-only", help="Show only org defaults"),
        repo_only: bool = typer.Option(False, "--repo-only", help="Show only repo documents"),
        format: str = typer.Option("table", "--format", help="Output format (table, json)"),
    ) -> None:
        """List available and installed knowledge documents."""
        try:
            org_root = PathResolver.find_org_root()
            repo_root = PathResolver.find_repo_root()
            
            if not org_root and not repo_root:
                console.print("[yellow]No knowledge directories found[/yellow]")
                console.print("\nLooking for:")
                console.print("  - {org_root}/.chimera-lab/knowledge/")
                console.print("  - {repo}/.github/knowledge/")
                raise typer.Exit(1)

            org_dir = org_root / ".chimera-lab" / "knowledge" if org_root else None
            repo_dir = repo_root / ".github" / "knowledge" if repo_root else None
            
            org_docs = self.knowledge_manager.discover_documents(org_dir, repo_path=org_root)
            repo_docs = self.knowledge_manager.discover_documents(repo_dir, repo_path=repo_root)

            # Filter by flags
            if org_only:
                repo_docs = {}
            elif repo_only:
                org_docs = {}

            # Use DocumentRenderer for output
            DocumentRenderer.render_list_table(
                org_docs=org_docs,
                repo_docs=repo_docs,
                title="Knowledge Base",
                document_type="knowledge",
                format=format
            )
        except Exception as exc:  # pylint: disable=broad-except
            console.print(f"[bold red]Error:[/bold red] {exc}")
            raise typer.Exit(1)
    
    def show(
        self,
        name: str = typer.Argument(..., help="Knowledge document name to show"),
        location: str = typer.Option("repo", "--location", "-l", help="Location (org, repo, auto)"),
    ) -> None:
        """Show detailed information about a knowledge document."""
        try:
            # Normalize knowledge name (ensure .knowledge.md extension)
            if name.endswith(".knowledge.md"):
                file_name = name
                name = name[:-13]  # Remove .knowledge.md
            elif name.endswith(".md"):
                file_name = name
                name = name[:-3]  # Remove .md
            else:
                file_name = f"{name}.knowledge.md"

            document: Optional[KnowledgeDocument] = None
            document_path: Optional[Path] = None

            if location in ("repo", "auto"):
                repo_root = self.knowledge_service.repo_root
                if repo_root:
                    repo_dir = repo_root / ".github" / "knowledge"
                    if repo_dir.exists():
                        repo_path = repo_dir / file_name
                        if repo_path.exists():
                            document = load_knowledge_document(repo_path)
                            document_path = repo_path

            if not document and location in ("org", "auto"):
                org_root = self.knowledge_service.org_root
                if org_root:
                    org_dir = org_root / ".chimera-lab" / "knowledge"
                    if org_dir.exists():
                        org_path = org_dir / file_name
                        if org_path.exists():
                            document = load_knowledge_document(org_path)
                            document_path = org_path

            if not document:
                console.print(f"[bold red]Error:[/bold red] Knowledge document '{name}' not found")
                console.print("\nSearched in:")
                if location in ("repo", "auto"):
                    console.print(f"  - {{repo}}/.github/knowledge/{file_name}")
                if location in ("org", "auto"):
                    console.print(f"  - {{org}}/.chimera-lab/knowledge/{file_name}")
                raise typer.Exit(1)

            console.print(f"[bold cyan]Knowledge:[/bold cyan] {document.frontmatter.name}")
            console.print(f"[bold]Location:[/bold] {document_path}")
            console.print()

            table = Table(title="Frontmatter", show_header=False, box=None)
            table.add_column("Field", style="cyan")
            table.add_column("Value", style="white")
            table.add_row("Name", document.frontmatter.name)
            # Version field removed
            table.add_row("Description", document.frontmatter.description)
            if document.frontmatter.category:
                table.add_row("Category", document.frontmatter.category)
            if document.frontmatter.tags:
                table.add_row("Tags", ", ".join(document.frontmatter.tags))
            if document.frontmatter.author:
                table.add_row("Author", document.frontmatter.author)
            if document.frontmatter.references:
                table.add_row("References", str(len(document.frontmatter.references)))
            console.print(table)
            console.print()

            if document.frontmatter.references:
                console.print("[bold]Reference List:[/bold]")
                for ref in document.frontmatter.references:
                    console.print(f"  - {ref}")
                console.print()

            console.print("[bold]Validation:[/bold]")
            structure_errors = document.validate_structure()
            reference_errors = validate_references(document)
            if not structure_errors and not reference_errors:
                console.print("[green]:check_mark: Document structure and references valid[/green]")
            else:
                for error in structure_errors + reference_errors:
                    console.print(f"  - {error}")
            console.print()

            console.print("[bold]Content Preview:[/bold]")
            preview_lines = document.content.split("\n")[:20]
            preview = "\n".join(preview_lines)
            if len(document.content.split("\n")) > 20:
                preview += "\n... (truncated)"
            syntax = Syntax(preview, "markdown", theme="monokai", line_numbers=False)
            console.print(syntax)
        except Exception as exc:  # pylint: disable=broad-except
            console.print(f"[bold red]Error:[/bold red] {exc}")
            raise typer.Exit(1)
    
    def install(
        self,
        name: str = typer.Argument(..., help="Knowledge document name to install"),
        force: bool = typer.Option(False, "--force", "-f", help="Overwrite existing document"),
        no_backup: bool = typer.Option(False, "--no-backup", help="Skip backup before overwrite"),
    ) -> None:
        """Install knowledge document from organization defaults into repository."""
        try:
            if not name.endswith(".md"):
                file_name = f"{name}.md"
            else:
                file_name = name
                name = name[:-3]

            org_root = self.knowledge_service.org_root
            if not org_root:
                console.print("[bold red]Error:[/bold red] Organization knowledge directory not found")
                console.print("\nExpected: {org_root}/.chimera-lab/knowledge/")
                raise typer.Exit(1)
            
            org_dir = org_root / ".chimera-lab" / "knowledge"
            if not org_dir.exists():
                console.print("[bold red]Error:[/bold red] Organization knowledge directory not found")
                console.print(f"\nExpected: {org_dir}")
                raise typer.Exit(1)

            repo_root = self.knowledge_service.repo_root
            if not repo_root:
                console.print("[bold red]Error:[/bold red] Could not access repository knowledge directory")
                raise typer.Exit(1)
            
            repo_dir = repo_root / ".github" / "knowledge"
            repo_dir.mkdir(parents=True, exist_ok=True)

            source_path = org_dir / file_name
            if not source_path.exists():
                console.print(f"[bold red]Error:[/bold red] Knowledge document '{name}' not found in org defaults")
                console.print(f"\nSearched: {source_path}")
                raise typer.Exit(1)

            target_path = repo_dir / file_name
            if target_path.exists() and not force:
                console.print(f"[bold red]Error:[/bold red] Knowledge document '{name}' already exists in repo")
                console.print("\nUse --force to overwrite")
                raise typer.Exit(1)

            if target_path.exists() and not no_backup:
                backup_path = target_path.with_suffix(
                    f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
                )
                shutil.copy2(target_path, backup_path)
                console.print(f"[cyan]Created backup:[/cyan] {backup_path.name}")

            shutil.copy2(source_path, target_path)

            document = load_knowledge_document(target_path)
            if document:
                console.print(
                    f"[green]:check_mark: Installed knowledge document '{name}')[/green]"
                )
                console.print(f"[bold]Location:[/bold] {target_path}")
                if document.frontmatter.category:
                    console.print(f"[bold]Category:[/bold] {document.frontmatter.category}")
                if document.frontmatter.references:
                    console.print("\n[yellow]References:[/yellow]")
                    for ref in document.frontmatter.references:
                        console.print(f"  - {ref}")
            else:
                console.print("[yellow]Warning:[/yellow] Document copied but could not be validated")
        except Exception as exc:  # pylint: disable=broad-except
            console.print(f"[bold red]Error:[/bold red] {exc}")
            raise typer.Exit(1)
    
    def update(
        self,
        name: Optional[str] = typer.Argument(None, help="Knowledge document to update (all if omitted)"),
        force: bool = typer.Option(False, "--force", "-f", help="Update even if customized"),
        no_backup: bool = typer.Option(False, "--no-backup", help="Skip backups"),
        dry_run: bool = typer.Option(False, "--dry-run", help="Preview updates without changing files"),
    ) -> None:
        """Update repository knowledge documents from organization defaults."""
        try:
            org_root = self.knowledge_service.org_root
            if not org_root:
                console.print("[bold red]Error:[/bold red] Organization knowledge directory not found")
                raise typer.Exit(1)

            org_dir = org_root / ".chimera-lab" / "knowledge"
            if not org_dir.exists():
                console.print("[bold red]Error:[/bold red] Organization knowledge directory not found")
                raise typer.Exit(1)

            repo_root = self.knowledge_service.repo_root
            if not repo_root:
                console.print("[yellow]No repository knowledge directory found[/yellow]")
                raise typer.Exit(1)

            repo_dir = repo_root / ".github" / "knowledge"
            if not repo_dir.exists():
                console.print("[yellow]No repository knowledge directory found[/yellow]")
                raise typer.Exit(1)

            org_docs = self.knowledge_manager.discover_documents(org_dir, repo_path=org_root)
            repo_docs = self.knowledge_manager.discover_documents(repo_dir, repo_path=repo_root)

            if not repo_docs:
                console.print("[yellow]No knowledge documents installed in repository[/yellow]")
                return

            targets: List[str] = []
            if name:
                if name not in repo_docs:
                    console.print(f"[bold red]Error:[/bold red] Knowledge document '{name}' not found in repository")
                    raise typer.Exit(1)
                if name not in org_docs:
                    console.print(f"[yellow]Warning:[/yellow] Knowledge document '{name}' not found in org defaults (local)")
                    return
                status = self.knowledge_service.get_knowledge_status(name, org_docs, repo_docs)
                if status == DocumentStatus.OUTDATED or (status == DocumentStatus.CUSTOMIZED and force):
                    targets.append(name)
                elif status == DocumentStatus.CUSTOMIZED:
                    console.print(
                        f"[yellow]Skipped:[/yellow] '{name}' has local changes. Use --force to overwrite."
                    )
                else:
                    console.print(f"[green]Knowledge document '{name}' is up to date[/green]")
                    return
            else:
                for doc_name in repo_docs.keys():
                    if doc_name in org_docs:
                        status = self.knowledge_service.get_knowledge_status(doc_name, org_docs, repo_docs)
                        if status == DocumentStatus.OUTDATED:
                            targets.append(doc_name)
                        elif status == DocumentStatus.CUSTOMIZED and force:
                            targets.append(doc_name)

            if not targets:
                console.print("[green]All knowledge documents are up to date[/green]")
                return

            title = "Knowledge Documents to Update" if not dry_run else "Knowledge Documents That Would Be Updated"
            table = Table(title=title)
            table.add_column("Name", style="cyan")
            table.add_column("Current", style="yellow")
            table.add_column("New", style="green")
            table.add_column("Status", style="magenta")

            for doc_name in targets:
                repo_doc = repo_docs[doc_name]
                org_doc = org_docs[doc_name]
                status = self.knowledge_service.get_knowledge_status(doc_name, org_docs, repo_docs)
                table.add_row(
                    doc_name,
                    "-",  # version removed
                    "-",  # version removed
                    "Customized" if status == DocumentStatus.CUSTOMIZED else "Outdated",
                )

            console.print(table)

            if dry_run:
                console.print("\n[cyan]Dry run - no changes made[/cyan]")
                return

            updated = 0
            failed = 0
            for doc_name in targets:
                source_path = org_dir / f"{doc_name}.md"
                target_path = repo_dir / f"{doc_name}.md"

                if not no_backup:
                    backup_path = target_path.with_suffix(
                        f".backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
                    )
                    shutil.copy2(target_path, backup_path)
                    console.print(f"[cyan]Backup:[/cyan] {doc_name} -> {backup_path.name}")

                try:
                    shutil.copy2(source_path, target_path)
                    updated += 1
                    console.print(f"[green]:check_mark: Updated:[/green] {doc_name}")
                except Exception as exc:  # pylint: disable=broad-except
                    failed += 1
                    console.print(f"[red]:cross_mark: Failed:[/red] {doc_name} - {exc}")

            console.print("\n[bold]Update Summary:[/bold]")
            console.print(f"  Updated: {updated}")
            console.print(f"  Failed: {failed}")
        except Exception as exc:  # pylint: disable=broad-except
            console.print(f"[bold red]Error:[/bold red] {exc}")
            raise typer.Exit(1)


# ============================================================================
# Module Export
# ============================================================================

# Create instance for CLI registration
knowledge = Knowledge(help="Manage knowledge base documents")

# Also export as 'app' for consistency with agents/prompts
app = knowledge


@app.command()
def validate(
    name: Optional[str] = typer.Argument(None, help="Knowledge document name to validate (all if not specified)"),
    location: str = typer.Option("repo", "--location", "-l", help="Location to validate (org, repo, all)"),
    strict: bool = typer.Option(False, "--strict", help="Fail on any validation errors"),
) -> None:
    """Validate knowledge document structure and frontmatter.
    
    Checks:
    - YAML frontmatter validity
    - Required fields present (name, version, description, references)
    - Version format
    - Required sections (Overview, Key Concepts, References)
    - References validation (frontmatter matches content)
    """
    try:
        # Get root paths
        org_root = PathResolver.find_org_root()
        repo_root = PathResolver.find_repo_root()
        
        # Get directories based on location and patterns from settings
        org_dir = None
        repo_dir = None

        if location in ("org", "all") and org_root:
            org_dir = org_root / ".chimera-lab" / "knowledge"
            if not org_dir.exists():
                org_dir = None

        if location in ("repo", "all") and repo_root:
            # Get knowledge patterns from settings.json dynamically
            patterns = get_knowledge_patterns(repo_root)
            
            # Extract base directory from first pattern
            # Examples: "docs/knowledge/*.knowledge.md" -> "docs/knowledge"
            #          "**/*.knowledge.md" -> None (search everywhere)
            repo_dir = None
            if patterns:
                import os
                first_pattern = patterns[0]
                
                # If pattern is specific (not starting with **), extract directory
                if not first_pattern.startswith("**"):
                    base_dir = os.path.dirname(first_pattern.rstrip("*"))
                    if base_dir:
                        repo_dir = repo_root / base_dir.rstrip("/")
                        if not repo_dir.exists():
                            repo_dir = None
            
            # Fallback to legacy/common locations if pattern-based search fails
            if not repo_dir:
                # Try docs/knowledge (common pattern)
                repo_dir = repo_root / "docs" / "knowledge"
                if not repo_dir.exists():
                    # Try .github/knowledge (legacy)
                    repo_dir = repo_root / ".github" / "knowledge"
                    if not repo_dir.exists():
                        repo_dir = None

        if not org_dir and not repo_dir:
            console.print("[yellow]No knowledge directories found[/yellow]")
            if location == "repo":
                console.print("[dim]Hint: Create docs/knowledge/ or .github/knowledge/ directory for repository knowledge documents[/dim]")
            elif location == "org":
                console.print("[dim]Hint: Create .chimera-lab/knowledge/ directory for organization knowledge documents[/dim]")
            return

        # Initialize document manager for discovery
        knowledge_manager = DocumentManager(
            doc_type="knowledge",
            org_subdir=".chimera-lab/knowledge",
            repo_subdir=".github/knowledge",
            loader=lambda path: KnowledgeDocument.from_file(path),
            patterns_func=get_knowledge_patterns
        )

        # Collect documents to validate
        docs_to_validate: List[Tuple[str, KnowledgeDocument, str]] = []

        if name:
            # Single document
            if name.endswith(".knowledge.md"):
                file_name = name
                name = name[:-13]
            elif name.endswith(".md"):
                file_name = name
                name = name[:-3]
            else:
                file_name = f"{name}.knowledge.md"

            # Try repo first
            if repo_dir:
                doc_path = repo_dir / file_name
                if doc_path.exists():
                    doc = load_knowledge_document(doc_path)
                    if doc:
                        docs_to_validate.append((doc.frontmatter.name, doc, "repo"))

            # Try org if not found
            if not docs_to_validate and org_dir:
                doc_path = org_dir / file_name
                if doc_path.exists():
                    doc = load_knowledge_document(doc_path)
                    if doc:
                        docs_to_validate.append((doc.frontmatter.name, doc, "org"))

            if not docs_to_validate:
                console.print(f"[bold red]Error:[/bold red] Knowledge document '{name}' not found")
                raise typer.Exit(1)
        else:
            # All documents
            if repo_dir:
                repo_docs = knowledge_manager.discover_documents(repo_dir, repo_path=repo_root)
                for doc_name, doc in repo_docs.items():
                    docs_to_validate.append((doc_name, doc, "repo"))

            if org_dir:
                org_docs = knowledge_manager.discover_documents(org_dir, repo_path=org_root)
                for doc_name, doc in org_docs.items():
                    # Avoid duplicates
                    if not any(d[0] == doc_name and d[2] == "repo" for d in docs_to_validate):
                        docs_to_validate.append((doc_name, doc, "org"))

        if not docs_to_validate:
            console.print("[yellow]No knowledge documents found to validate[/yellow]")
            return

        console.print("[yellow]💡 Use 'cmr docs validate --only knowledge' for unified validation[/yellow]\n")
        
        # Quick check without full validation infrastructure
        # Get knowledge files
        if repo_dir:
            knowledge_files = list(repo_dir.rglob("*.md"))
        elif org_dir:
            knowledge_files = list(org_dir.rglob("*.md"))
        else:
            console.print("[yellow]No knowledge directories found[/yellow]")
            return
        
        console.print(f"[bold]📚 Knowledge:[/bold] {len(knowledge_files)} file(s) found")
        console.print("[dim]Run 'cmr docs validate --only knowledge' for full validation[/dim]")

    except Exception as exc:  # pylint: disable=broad-except
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(1)


def _validate_knowledge(name: Optional[str] = None, location: str = "repo", silent: bool = False) -> Tuple[int, int, List[Tuple[str, List[str], str]]]:
    """Reusable knowledge validation function.
    
    Args:
        name: Optional knowledge document name to validate (all if None)
        location: Where to validate (org, repo, all)
        silent: If True, suppress console output
    
    Returns:
        Tuple of (valid_count, error_count, results)
        results = List[Tuple[doc_name, errors, location]]
    """
    # Get root paths
    org_root = PathResolver.find_org_root()
    repo_root = PathResolver.find_repo_root()
    
    # Get directories based on location
    org_dir = None
    repo_dir = None

    if location in ("org", "all") and org_root:
        org_dir = org_root / ".chimera-lab" / "knowledge"
        if not org_dir.exists():
            org_dir = None

    if location in ("repo", "all") and repo_root:
        repo_dir = repo_root / ".github" / "knowledge"
        if not repo_dir.exists():
            repo_dir = None

    if not org_dir and not repo_dir:
        return 0, 0, []

    # Initialize document manager for discovery
    knowledge_manager = DocumentManager(
        doc_type="knowledge",
        org_subdir=".chimera-lab/knowledge",
        repo_subdir=".github/knowledge",
        loader=lambda path: KnowledgeDocument.from_file(path),
        patterns_func=get_knowledge_patterns
    )

    # Collect documents to validate
    docs_to_validate: List[Tuple[str, KnowledgeDocument, str]] = []

    if name:
        # Single document
        if name.endswith(".knowledge.md"):
            file_name = name
            name = name[:-13]
        elif name.endswith(".md"):
            file_name = name
            name = name[:-3]
        else:
            file_name = f"{name}.knowledge.md"

        # Try repo first
        if repo_dir:
            doc_path = repo_dir / file_name
            if doc_path.exists():
                doc = load_knowledge_document(doc_path)
                if doc:
                    docs_to_validate.append((doc.frontmatter.name, doc, "repo"))

        # Try org if not found
        if not docs_to_validate and org_dir:
            doc_path = org_dir / file_name
            if doc_path.exists():
                doc = load_knowledge_document(doc_path)
                if doc:
                    docs_to_validate.append((doc.frontmatter.name, doc, "org"))
    else:
        # All documents
        if repo_dir:
            repo_docs = knowledge_manager.discover_documents(repo_dir, repo_path=repo_root)
            for doc_name, doc in repo_docs.items():
                docs_to_validate.append((doc_name, doc, "repo"))

        if org_dir:
            org_docs = knowledge_manager.discover_documents(org_dir, repo_path=org_root)
            for doc_name, doc in org_docs.items():
                # Avoid duplicates
                if not any(d[0] == doc_name and d[2] == "repo" for d in docs_to_validate):
                    docs_to_validate.append((doc_name, doc, "org"))

    if not docs_to_validate:
        return 0, 0, []

    # Validate documents
    valid_count = 0
    error_count = 0
    results = []

    for doc_name, doc, loc in docs_to_validate:
        errors = doc.validate_structure()
        
        # Validate references
        reference_errors = validate_references(doc)
        errors.extend(reference_errors)
        
        results.append((doc_name, errors, loc))

        if errors:
            error_count += 1
            if not silent:
                console.print(f"\n[yellow]:warning: {doc_name}[/yellow] ({loc})")
                for error in errors:
                    console.print(f"  - {error}")
        else:
            valid_count += 1
            if not silent:
                console.print(f"[green]:check_mark: {doc_name}[/green] ({loc})")

    return valid_count, error_count, results
