"""Documentation management commands (unified structure).

This module provides unified documentation management:
- docs check/fix - Documentation quality control
- docs agents/ - AI agent documents (moved from top-level)
- docs knowledge/ - Knowledge base documents (moved from top-level)  
- docs prompts/ - Prompt template documents (moved from top-level)
- docs templates/ - Template-based documentation operations
"""

from pathlib import Path
from typing import List, Optional
import os
from fnmatch import fnmatch

import typer

from cmrlab.validators.docs_validator import DocsValidator
from cmrlab.utils.fixers import DocsFixerOrchestrator
from cmrlab.fixers.markdown_fixer import MarkdownFixer
from cmrlab.utils.template_rules import add_validation_to_meta
from cmrlab.core.file_filter import get_markdown_files, get_markdown_files_with_patterns
from cmrlab.utils.console import console
from cmrlab.utils.patterns import get_docs_default_pattern
from cmrlab.types.variables import VariableContext
from cmrlab.types.config import (
    OrgConfig,
    RepoConfig,
    get_org_config_path,
    get_repo_config_path,
)
from cmrlab.utils.substitution import substitute_text
import re

def _relpath(path: Path) -> Path:
    """Return path relative to CWD when possible for user-friendly output."""
    if path is None:
        return Path(".")
    try:
        return path.resolve().relative_to(Path.cwd())
    except ValueError:
        return path.resolve()


def _print_file_list(files: List[Path], repo_path: Path, label: str = "Files") -> None:
    """Print formatted list of files with relative paths.
    
    Args:
        files: List of file paths
        repo_path: Repository root path for relative path calculation
        label: Label to show (e.g., "Files to check", "Files to process")
    """
    console.print(f"\n[bold]{label}:[/bold] {len(files)} markdown files\n")
    for file in files:
        rel_path = file.relative_to(repo_path)
        console.print(f"  [dim]→[/dim] {rel_path}")
    console.print()


def _print_directory_stats(files: List[Path], repo_path: Path) -> None:
    """Print directory statistics ordered by file count.
    
    Args:
        files: List of file paths
        repo_path: Repository root path for relative path calculation
    """
    from collections import defaultdict
    
    # Group files by directory
    dir_counts: dict = defaultdict(int)
    for file in files:
        rel_path = file.relative_to(repo_path)
        # Get directory path (or '.' for root)
        dir_path = str(rel_path.parent) if rel_path.parent != Path('.') else '.'
        dir_counts[dir_path] += 1
    
    # Sort by count (descending), then by path name
    sorted_dirs = sorted(dir_counts.items(), key=lambda x: (-x[1], x[0]))
    
    if sorted_dirs:
        console.print("[bold]Directories by file count:[/bold]\n")
        for dir_path, count in sorted_dirs:
            # Format: show count and directory
            console.print(f"  [cyan]{count:3d}[/cyan] files in [magenta]{dir_path}[/magenta]")
        console.print()


def _format_message_with_emoji_shorthands(message: str) -> str:
    """Format message to show emojis with their shorthand notation.
    
    Converts references to emojis in messages to show both the emoji
    and its shorthand without colons, e.g., "✅[check_mark]"
    
    Args:
        message: Original message text
        
    Returns:
        Formatted message with emoji shorthands
    """
    # Common emoji mappings used in validators
    emoji_to_shorthand = {
        # Status indicators
        "✅": "check_mark",
        "❌": "cross_mark", 
        "⚠️": "warning",
        "ℹ️": "information_source",
        "✓": "check",
        "✗": "x",
        
        # Documentation
        "📝": "memo",
        "📋": "clipboard",
        "📖": "book",
        "📚": "books",
        "📜": "scroll",
        
        # Navigation
        "🔗": "link",
        "→": "arrow_right",
        "←": "arrow_left",
        "↑": "arrow_up",
        "↓": "arrow_down",
        
        # Actions
        "🔍": "mag",
        "✏️": "pencil2",
        "🚀": "rocket",
        "⚡": "zap",
        "🎯": "dart",
        
        # Files and Storage
        "📁": "file_folder",
        "💾": "floppy_disk",
        "🗄️": "file_cabinet",
        
        # Monitoring
        "⏱️": "stopwatch",
        "📊": "bar_chart",
        "🐛": "bug",
        "⏩": "fast_forward",
        
        # People and Communication
        "👥": "busts_in_silhouette",
        "🆘": "sos",
        
        # Numbers
        "1️⃣": "one",
        "2️⃣": "two",
        "3️⃣": "three",
        "4️⃣": "four",
        "5️⃣": "five",
    }
    
    # Replace emoji shortcodes like :check_mark: with emoji[shorthand]
    # Pattern: :shortcode: → emoji\\[shortcode]
    def replace_shortcode(match):
        shortcode = match.group(1)
        # Find emoji for this shortcode
        for emoji, code in emoji_to_shorthand.items():
            if code == shortcode:
                return f"{emoji}\\[{shortcode}]"
        # If not found, return original
        return match.group(0)
    
    message = re.sub(r':([a-z_0-9]+):', replace_shortcode, message)
    
    # Also replace standalone emojis with emoji\\[shorthand] format (Rich-safe)
    for emoji, shorthand in emoji_to_shorthand.items():
        if emoji in message:
            # Don't replace if already has shorthand notation
            if f"{emoji}\\[" not in message and f"{emoji}[" not in message:
                message = message.replace(emoji, f"{emoji}\\[{shorthand}]")
    
    return message


# ============================================================================
# Main docs app (parent group) 
# ============================================================================

def _list_all_docs(path: str, format: str) -> None:
    """Internal function to list all documentation files (original list_docs logic)."""
    try:
        from pathlib import Path
        from rich.table import Table
        import json
        
        repo_path = Path(path).resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        if not repo_path.is_dir():
            console.print(f"[bold red]Error:[/bold red] Not a directory: {path}")
            raise typer.Exit(1)
        
        # Get all markdown files
        md_files = get_markdown_files(repo_path)
        
        if not md_files:
            console.print(f"[yellow]No documentation files found in {repo_path}[/yellow]")
            return
        
        # Sort files for consistent output
        md_files.sort()
        
        if format == "json":
            # Output as JSON
            files_data = [
                {
                    "name": f.name,
                    "path": str(f.relative_to(repo_path)),
                    "size": f.stat().st_size if f.exists() else 0,
                }
                for f in md_files
            ]
            console.print(json.dumps(files_data, indent=2))
        else:
            # Output as table
            table = Table(title=f"Documentation Files in {repo_path.name}")
            table.add_column("File", style="cyan", no_wrap=False)
            table.add_column("Path", style="magenta", no_wrap=False)
            table.add_column("Size", style="green", justify="right")
            
            for f in md_files:
                rel_path = f.relative_to(repo_path)
                size_kb = f.stat().st_size / 1024 if f.exists() else 0
                size_str = f"{size_kb:.1f} KB" if size_kb > 0 else "0 KB"
                
                table.add_row(
                    f.name,
                    str(rel_path.parent) if rel_path.parent != Path(".") else ".",
                    size_str
                )
            
            console.print(table)
            console.print(f"\n[bold]Total:[/bold] {len(md_files)} documentation files")
    
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


docs = typer.Typer(help="Unified documentation management")

# Create a callback that runs when no subcommand is provided
@docs.callback(invoke_without_command=True)
def docs_main(ctx: typer.Context) -> None:
    """List ALL documentation files in the repository."""
    # If a subcommand was invoked, don't run this function
    if ctx.invoked_subcommand is not None:
        return
    
    # Call the all docs function with defaults
    _list_all_docs(".", "table")

# Import subgroups from their respective modules
from cmrlab.commands.agents import app as agents_app, _validate_agents
from cmrlab.commands.prompts import app as prompts_app, _validate_prompts
from cmrlab.commands.knowledge import app as knowledge_app, _validate_knowledge

# Create headers subgroup for header validation commands
headers_app = typer.Typer(help="Header validation commands")

# Add subgroups to docs
docs.add_typer(agents_app, name="agents")
docs.add_typer(knowledge_app, name="knowledge")
docs.add_typer(prompts_app, name="prompts")
docs.add_typer(headers_app, name="headers")

# templates_app will be added at the end of this file after it's defined

# ============================================================================
# Documentation Files Listing
# ============================================================================

@docs.command("list")
def list_docs(
    path: str = typer.Argument(
        ".",
        help="Path to repository to scan for documentation files"
    ),
    category: str = typer.Option(
        "all",
        "--category", "-c",
        help="Category to list: all, docs, agents, prompts, knowledge"
    ),
    format: str = typer.Option(
        "table",
        "--format", "-f",
        help="Output format: table (default) or json"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v",
        help="Show detailed information (file size, last modified)"
    ),
    org_only: bool = typer.Option(
        False, "--org-only",
        help="Show only organization defaults (agents/prompts/knowledge)"
    ),
    repo_only: bool = typer.Option(
        False, "--repo-only",
        help="Show only repository files (agents/prompts/knowledge)"
    ),
) -> None:
    """List documentation files by category.
    
    Categories:
    - all: All documentation files (default)
    - docs: General documentation (README, policies, etc.)
    - agents: AI agent files (*.agent.md)
    - prompts: Prompt templates (*.prompt.md)
    - knowledge: Knowledge base files (*.knowledge.md)
    
    Examples:
      cmr docs list                    # List all categories
      cmr docs list -c agents          # List only agents
      cmr docs list -c docs --verbose  # List docs with details
      cmr docs list --org-only         # Show only org defaults
      cmr docs list -f json            # Output as JSON
    """
    try:
        from pathlib import Path
        from rich.table import Table
        import json
        from cmrlab.core.path_resolver import PathResolver
        from cmrlab.commands.agents import get_org_agents_dir, get_repo_agents_dir
        from cmrlab.commands.prompts import get_org_prompts_dir, get_repo_prompts_dir
        
        repo_path = Path(path).resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        if not repo_path.is_dir():
            console.print(f"[bold red]Error:[/bold red] Not a directory: {path}")
            raise typer.Exit(1)
        
        # Validate category
        valid_categories = ["all", "docs", "agents", "prompts", "knowledge"]
        if category not in valid_categories:
            console.print(f"[bold red]Error:[/bold red] Invalid category: {category}")
            console.print(f"Valid categories: {', '.join(valid_categories)}")
            raise typer.Exit(1)
        
        # Get org and repo roots for agents/prompts/knowledge
        try:
            org_root = PathResolver.find_org_root()
            repo_root = PathResolver.find_repo_root()
        except Exception:
            org_root = None
            repo_root = repo_path
        
        results = {}
        
        # === DOCS CATEGORY ===
        if category in ["all", "docs"]:
            md_files = get_markdown_files(repo_path)
            general_docs = []
            for f in md_files:
                name = f.name.lower()
                if (name.endswith('.agent.md') or 
                    name.endswith('.knowledge.md') or 
                    name.endswith('.prompt.md')):
                    continue
                general_docs.append(f)
            
            general_docs.sort()
            results["docs"] = {
                "title": "General Documentation",
                "files": general_docs,
                "emoji": "📝"
            }
        
        # === AGENTS CATEGORY ===
        if category in ["all", "agents"]:
            org_dir = get_org_agents_dir() if not repo_only else None
            repo_dir = get_repo_agents_dir(create=False) if not org_only else None
            
            agent_files = []
            if org_dir and org_dir.exists():
                agent_files.extend(list(org_dir.rglob("*.md")))
            if repo_dir and repo_dir.exists():
                agent_files.extend(list(repo_dir.rglob("*.md")))
            
            agent_files.sort()
            results["agents"] = {
                "title": "AI Agents",
                "files": agent_files,
                "emoji": "🤖"
            }
        
        # === PROMPTS CATEGORY ===
        if category in ["all", "prompts"]:
            org_dir = get_org_prompts_dir() if not repo_only else None
            repo_dir = get_repo_prompts_dir(create=False) if not org_only else None
            
            prompt_files = []
            if org_dir and org_dir.exists():
                prompt_files.extend(list(org_dir.rglob("*.md")))
            if repo_dir and repo_dir.exists():
                prompt_files.extend(list(repo_dir.rglob("*.md")))
            
            prompt_files.sort()
            results["prompts"] = {
                "title": "Prompt Templates",
                "files": prompt_files,
                "emoji": "💬"
            }
        
        # === KNOWLEDGE CATEGORY ===
        if category in ["all", "knowledge"]:
            # Find knowledge directories
            org_knowledge_dir = None
            repo_knowledge_dir = None
            
            if org_root and not repo_only:
                org_knowledge_dir = org_root / ".chimera-lab" / "knowledge"
                if not org_knowledge_dir.exists():
                    org_knowledge_dir = org_root / ".github" / "knowledge"
            
            if not org_only:
                repo_knowledge_dir = repo_root / ".github" / "knowledge"
                if not repo_knowledge_dir.exists():
                    repo_knowledge_dir = repo_root / "docs" / "knowledge"
            
            knowledge_files = []
            if org_knowledge_dir and org_knowledge_dir.exists():
                knowledge_files.extend(list(org_knowledge_dir.rglob("*.md")))
            if repo_knowledge_dir and repo_knowledge_dir.exists():
                knowledge_files.extend(list(repo_knowledge_dir.rglob("*.md")))
            
            knowledge_files.sort()
            results["knowledge"] = {
                "title": "Knowledge Base",
                "files": knowledge_files,
                "emoji": "📚"
            }
        
        # === OUTPUT ===
        if format == "json":
            json_data = {}
            for cat, data in results.items():
                json_data[cat] = [
                    {
                        "name": f.name,
                        "path": str(f),
                        "size": f.stat().st_size if f.exists() else 0,
                        "modified": f.stat().st_mtime if f.exists() and verbose else None
                    }
                    for f in data["files"]
                ]
            console.print(json.dumps(json_data, indent=2))
        else:
            # Table output
            total_files = 0
            for cat, data in results.items():
                files = data["files"]
                if not files:
                    continue
                
                table = Table(title=f"{data['emoji']} {data['title']}")
                table.add_column("File", style="cyan", no_wrap=False)
                table.add_column("Path", style="magenta", no_wrap=False)
                
                if verbose:
                    table.add_column("Size", style="green", justify="right")
                    table.add_column("Modified", style="yellow")
                
                for f in files:
                    try:
                        rel_path = f.relative_to(repo_path)
                    except ValueError:
                        # File outside repo (org defaults)
                        rel_path = f
                    
                    parent = str(rel_path.parent) if rel_path.parent != Path(".") else "."
                    
                    if verbose:
                        size_kb = f.stat().st_size / 1024 if f.exists() else 0
                        size_str = f"{size_kb:.1f} KB"
                        
                        import datetime
                        mtime = f.stat().st_mtime if f.exists() else 0
                        modified = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
                        
                        table.add_row(f.name, parent, size_str, modified)
                    else:
                        table.add_row(f.name, parent)
                
                console.print(table)
                console.print(f"  [dim]{len(files)} file(s)[/dim]\n")
                total_files += len(files)
            
            if total_files == 0:
                console.print(f"[yellow]No files found for category: {category}[/yellow]")
            else:
                console.print(f"[bold]Total:[/bold] {total_files} file(s)")
    
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        import traceback
        traceback.print_exc()
        raise typer.Exit(1)


@docs.command()
def headers(
    format: str = typer.Option(
        "table",
        "--format",
        help="Output format: table (default) or json"
    ),
) -> None:
    """List all typed headers recognized by chimera-lab CLI.
    
    Shows the standard headers defined in the organization's RULES.md
    with their mandatory emoji prefixes. These headers have special meaning
    and validation rules in chimera-lab documentation.
    
    Header types:
    - Fixed content: Must match exactly (e.g., "Overview", "References")
    - Variable content: Flexible text allowed (e.g., "Guide: X", "Step: Y")
    """
    try:
        from rich.table import Table
        import json
        from cmrlab.validators.header_emoji_rules import HeaderEmojiRulesValidator
        
        # Get typed headers from validator
        typed_headers = HeaderEmojiRulesValidator.TYPED_HEADERS
        
        # Convert to list of dicts for display
        header_list = []
        for header_name, (emoji, is_variable) in sorted(typed_headers.items()):
            header_list.append({
                "name": header_name.title(),
                "emoji": emoji,
                "content_type": "Variable" if is_variable else "Fixed",
                "description": _get_header_description(header_name, is_variable)
            })
        
        if format == "json":
            console.print(json.dumps(header_list, indent=2))
        else:
            # Output as table
            table = Table(title="Chimera-lab Typed Headers")
            table.add_column("Header Name", style="cyan", no_wrap=False)
            table.add_column("Emoji", style="white", width=8, justify="center")
            table.add_column("Shortcode", style="yellow", width=28, no_wrap=True)
            table.add_column("Content", style="magenta", width=10)
            table.add_column("Description", style="white", no_wrap=False)
            
            for header in header_list:
                # Show both rendered emoji and escaped shortcode
                emoji_rendered = header['emoji']  # Let Rich convert this
                emoji_shortcode = header['emoji'].replace(':', '\\:')  # Escaped for display
                table.add_row(
                    header["name"],
                    emoji_rendered,
                    emoji_shortcode,
                    header["content_type"],
                    header["description"]
                )
            
            console.print(table)
            console.print(f"\n[bold]Total:[/bold] {len(header_list)} typed headers")
            
            # Summary stats
            fixed_count = sum(1 for h in header_list if h["content_type"] == "Fixed")
            variable_count = sum(1 for h in header_list if h["content_type"] == "Variable")
            console.print(f"  [cyan]Fixed content:[/cyan] {fixed_count}")
            console.print(f"  [magenta]Variable content:[/magenta] {variable_count}")
    
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


def _get_header_description(header_name: str, is_variable: bool) -> str:
    """Get description for a typed header.
    
    Args:
        header_name: Header name (lowercase)
        is_variable: Whether content is variable
        
    Returns:
        Description string
    """
    descriptions = {
        'table of contents': "Document navigation section",
        'appendix': "Supplementary material",
        'chapter': "Major document section (e.g., 'Chapter: Introduction')",
        'common problems': "Known issues and solutions",
        'components': "System components description",
        'configuration': "Configuration options and settings",
        'contributing': "Contribution guidelines",
        'credits': "Contributors and acknowledgments",
        'customization': "Customization options",
        'files': "File listings and descriptions",
        'guide': "Step-by-step guides (e.g., 'Guide: Setup')",
        'step': "Individual step in guide/chapter",
        'installation': "Installation instructions",
        'introduction': "Introductory content",
        'material': "Materials and resources",
        'notes': "Additional notes and remarks",
        'overview': "High-level overview",
        'references': "External references and links",
        'requirements': "Prerequisites and requirements",
        'see also': "Related topics and cross-references",
        'software': "Software dependencies",
        'structure': "Structural information",
        'sources': "Source materials and citations",
        'submodule': "Git submodule information",
        'technologies': "Technologies used",
        'terminology': "Terms and definitions",
        'to-do list': "Planned tasks and future work",
        'tools': "Tools and utilities",
        'usage': "Usage instructions and examples",
        'license': "License information",
        'warnings': "Important warnings and cautions",
    }
    return descriptions.get(header_name, "Standard header type")


# ============================================================================
# Quality Control Commands (check, validate, fix)
# ============================================================================

@docs.command()
def validate(
    path: str = typer.Argument(
        ".",
        help="Path to repository or file to validate"
    ),
    only: Optional[str] = typer.Option(
        None,
        "--only",
        help="Validate only specific category: all, docs, agents, prompts, knowledge"
    ),
    categories: Optional[str] = typer.Option(
        None,
        "--categories",
        help="Comma-separated categories to validate (e.g., 'docs,agents')"
    ),
    strict: bool = typer.Option(
        False,
        "--strict",
        help="Exit with error if any warnings found"
    ),
    format: str = typer.Option(
        "table",
        "--format",
        help="Output format: table (default), summary, or detailed"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show files being checked"
    ),
    profile: bool = typer.Option(
        False,
        "--profile",
        help="Enable detailed performance profiling"
    ),
    pattern: Optional[List[str]] = typer.Option(
        None,
        "--pattern",
        help="Glob pattern for files to check (can be used multiple times)"
    ),
    ignore: Optional[List[str]] = typer.Option(
        None,
        "--ignore",
        help="Glob pattern for files to ignore (can be used multiple times)"
    ),
) -> None:
    """Validate documentation files with flexible category selection.
    
    By default, validates ALL documentation (docs + agents + prompts + knowledge).
    Use --only or --categories to validate specific categories.
    
    Examples:
        cmr docs validate                    # All categories
        cmr docs validate --only docs        # Only normal docs
        cmr docs validate --only agents      # Only agents
        cmr docs validate --categories docs,agents  # Specific categories
    
    Categories:
        all       - All documentation (default)
        docs      - Normal documentation (excludes agents/prompts/knowledge)
        agents    - Agent documents (.github/agents/)
        prompts   - Prompt templates (.github/prompts/)
        knowledge - Knowledge base (docs/knowledge/)
    
    Validates:
    - Link integrity and emoji prefixes
    - Header hierarchy and emoji prefixes
    - Table of Contents completeness
    - Markdown formatting (MD032, trailing whitespace)
    - Repository structure (.chimera-lab, required files)
    
    Template is auto-detected from .chimera-lab/meta.json.
    """
    try:
        from cmrlab.utils.patterns import get_agent_patterns, get_prompt_patterns, get_knowledge_patterns
        
        resolved_path = Path(path).resolve()
        
        if not resolved_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        # Parse category selection
        if only and categories:
            console.print(f"[bold red]Error:[/bold red] Cannot use both --only and --categories")
            raise typer.Exit(1)
        
        # Determine which categories to validate
        selected_categories = set()
        if only:
            if only == "all":
                selected_categories = {"docs", "agents", "prompts", "knowledge"}
            elif only in ["docs", "agents", "prompts", "knowledge"]:
                selected_categories = {only}
            else:
                console.print(f"[bold red]Error:[/bold red] Invalid category '{only}'. Use: all, docs, agents, prompts, knowledge")
                raise typer.Exit(1)
        elif categories:
            for cat in categories.split(","):
                cat = cat.strip()
                if cat not in ["docs", "agents", "prompts", "knowledge"]:
                    console.print(f"[bold red]Error:[/bold red] Invalid category '{cat}'. Use: docs, agents, prompts, knowledge")
                    raise typer.Exit(1)
                selected_categories.add(cat)
        else:
            # Default: validate all
            selected_categories = {"docs", "agents", "prompts", "knowledge"}
        
        # Find repository root and determine if validating single file
        single_file = None
        if resolved_path.is_file():
            single_file = resolved_path
            repo_path = resolved_path.parent
            current = repo_path
            while current.parent != current:
                if (current / ".chimera-lab").exists():
                    repo_path = current
                    break
                current = current.parent
        else:
            repo_path = resolved_path
            current = resolved_path
            while current.parent != current:
                if (current / ".chimera-lab").exists():
                    repo_path = current
                    break
                current = current.parent
        
        # Print header
        category_names = ", ".join(sorted(selected_categories))
        console.print(f"\n📋 [bold]Documentation Validation[/bold]")
        console.print(f"   Categories: [cyan]{category_names}[/cyan]")
        if single_file:
            console.print(f"   File: {_relpath(single_file)}\n")
        else:
            console.print(f"   Repository: {_relpath(repo_path)}\n")
        
        # Run validator once
        validator = DocsValidator(repo_path)
        if profile:
            validator.enable_profiling()
        
        # If validating single file, validate only that file
        if single_file:
            all_issues = validator.validate_file(single_file)
        else:
            all_issues = validator.validate_all()
        
        # Collect files by category
        category_files = {}
        total_errors = 0
        total_warnings = 0
        
        # If validating a single file, only show that category
        if single_file:
            # Determine which category the file belongs to
            single_file_str = str(single_file.resolve())
            
            # Filter issues for single file
            file_issues = [i for i in all_issues if i.file_path and str(Path(i.file_path).resolve()) == single_file_str]
            errors = sum(1 for i in file_issues if str(i.severity) == "ValidationSeverity.ERROR")
            warnings = sum(1 for i in file_issues if str(i.severity) == "ValidationSeverity.WARNING")
            total_errors += errors
            total_warnings += warnings
            
            # Determine category based on file path
            if ".github/agents" in single_file_str or single_file_str.endswith(".agent.md"):
                category_name = "🤖 Agent"
            elif ".github/prompts" in single_file_str or single_file_str.endswith(".prompt.md"):
                category_name = "💬 Prompt"
            elif "docs/knowledge" in single_file_str or single_file_str.endswith(".knowledge.md"):
                category_name = "📚 Knowledge"
            else:
                category_name = "📝 Documentation"
            
            if verbose or format == "table":
                console.print(f"{category_name} (1 file)")
                if errors > 0:
                    console.print(f"   [red]✗ {errors} error(s), {warnings} warning(s)[/red]")
                else:
                    console.print(f"   [green]✓ {warnings} warning(s)[/green]")
                console.print()
            
            category_files[category_name] = [single_file]
        else:
            # Process all categories normally
            # 1. Normal docs
            if "docs" in selected_categories:
                auto_ignore = [
                    ".github/agents/**",
                    ".github/prompts/**",
                    "docs/knowledge/**"
                ]
                combined_ignore = list(auto_ignore)
                if ignore:
                    combined_ignore.extend(ignore)
                
                if resolved_path.is_file() and resolved_path.suffix == ".md":
                    docs_files = [resolved_path]
                else:
                    docs_files = get_markdown_files_with_patterns(
                        repo_path,
                        include_patterns=pattern,
                        ignore_patterns=combined_ignore
                    )
                
                category_files["docs"] = docs_files
                
                # Filter and count
                docs_file_paths = {str(f.resolve()) for f in docs_files}
                docs_issues = [i for i in all_issues if i.file_path and str(Path(i.file_path).resolve()) in docs_file_paths]
                errors = sum(1 for i in docs_issues if str(i.severity) == "ValidationSeverity.ERROR")
                warnings = sum(1 for i in docs_issues if str(i.severity) == "ValidationSeverity.WARNING")
                total_errors += errors
                total_warnings += warnings
                
                if verbose or format == "table":
                    console.print(f"📝 [bold]Normal Documentation[/bold] ({len(docs_files)} files)")
                    if errors > 0:
                        console.print(f"   [red]✗ {errors} error(s), {warnings} warning(s)[/red]")
                    else:
                        console.print(f"   [green]✓ {warnings} warning(s)[/green]")
                    console.print()
            
            # 2. Agents
            if "agents" in selected_categories:
                agent_patterns = get_agent_patterns(repo_path)
                if agent_patterns:
                    first_pattern = agent_patterns[0]
                    if not first_pattern.startswith("**"):
                        base_dir = os.path.dirname(first_pattern.rstrip("*"))
                        agents_dir = repo_path / base_dir.rstrip("/") if base_dir else repo_path / ".github" / "agents"
                    else:
                        agents_dir = repo_path / ".github" / "agents"
                else:
                    agents_dir = repo_path / ".github" / "agents"
                
                if agents_dir.exists():
                    agent_files = list(agents_dir.rglob("*.md"))
                    category_files["agents"] = agent_files
                    
                    agent_file_paths = {str(f.resolve()) for f in agent_files}
                    agent_issues = [i for i in all_issues if i.file_path and str(Path(i.file_path).resolve()) in agent_file_paths]
                    errors = sum(1 for i in agent_issues if str(i.severity) == "ValidationSeverity.ERROR")
                    warnings = sum(1 for i in agent_issues if str(i.severity) == "ValidationSeverity.WARNING")
                    total_errors += errors
                    total_warnings += warnings
                    
                    if verbose or format == "table":
                        console.print(f"🤖 [bold]Agents[/bold] ({len(agent_files)} files)")
                        if errors > 0:
                            console.print(f"   [red]✗ {errors} error(s), {warnings} warning(s)[/red]")
                        else:
                            console.print(f"   [green]✓ {warnings} warning(s)[/green]")
                        console.print()
                elif verbose or format == "table":
                    console.print(f"🤖 [bold]Agents[/bold] [dim](no directory found)[/dim]\n")
            
            # 3. Prompts
            if "prompts" in selected_categories:
                prompt_patterns = get_prompt_patterns(repo_path)
                if prompt_patterns:
                    first_pattern = prompt_patterns[0]
                    if not first_pattern.startswith("**"):
                        base_dir = os.path.dirname(first_pattern.rstrip("*"))
                        prompts_dir = repo_path / base_dir.rstrip("/") if base_dir else repo_path / ".github" / "prompts"
                    else:
                        prompts_dir = repo_path / ".github" / "prompts"
                else:
                    prompts_dir = repo_path / ".github" / "prompts"
                
                if prompts_dir.exists():
                    prompt_files = list(prompts_dir.rglob("*.md"))
                    category_files["prompts"] = prompt_files
                    
                    prompt_file_paths = {str(f.resolve()) for f in prompt_files}
                    prompt_issues = [i for i in all_issues if i.file_path and str(Path(i.file_path).resolve()) in prompt_file_paths]
                    errors = sum(1 for i in prompt_issues if str(i.severity) == "ValidationSeverity.ERROR")
                    warnings = sum(1 for i in prompt_issues if str(i.severity) == "ValidationSeverity.WARNING")
                    total_errors += errors
                    total_warnings += warnings
                    
                    if verbose or format == "table":
                        console.print(f"💬 [bold]Prompts[/bold] ({len(prompt_files)} files)")
                        if errors > 0:
                            console.print(f"   [red]✗ {errors} error(s), {warnings} warning(s)[/red]")
                        else:
                            console.print(f"   [green]✓ {warnings} warning(s)[/green]")
                        console.print()
                elif verbose or format == "table":
                    console.print(f"💬 [bold]Prompts[/bold] [dim](no directory found)[/dim]\n")
            
            # 4. Knowledge
            if "knowledge" in selected_categories:
                knowledge_patterns = get_knowledge_patterns(repo_path)
                if knowledge_patterns:
                    first_pattern = knowledge_patterns[0]
                    if not first_pattern.startswith("**"):
                        base_dir = os.path.dirname(first_pattern.rstrip("*"))
                        knowledge_dir = repo_path / base_dir.rstrip("/") if base_dir else repo_path / "docs" / "knowledge"
                    else:
                        knowledge_dir = repo_path / "docs" / "knowledge"
                else:
                    knowledge_dir = repo_path / "docs" / "knowledge"
                
                if not knowledge_dir.exists():
                    knowledge_dir = repo_path / ".github" / "knowledge"
                
                if knowledge_dir.exists():
                    knowledge_files = list(knowledge_dir.rglob("*.md"))
                    category_files["knowledge"] = knowledge_files
                    
                    knowledge_file_paths = {str(f.resolve()) for f in knowledge_files}
                    knowledge_issues = [i for i in all_issues if i.file_path and str(Path(i.file_path).resolve()) in knowledge_file_paths]
                    errors = sum(1 for i in knowledge_issues if str(i.severity) == "ValidationSeverity.ERROR")
                    warnings = sum(1 for i in knowledge_issues if str(i.severity) == "ValidationSeverity.WARNING")
                    total_errors += errors
                    total_warnings += warnings
                    
                    if verbose or format == "table":
                        console.print(f"📚 [bold]Knowledge[/bold] ({len(knowledge_files)} files)")
                        if errors > 0:
                            console.print(f"   [red]✗ {errors} error(s), {warnings} warning(s)[/red]")
                        else:
                            console.print(f"   [green]✓ {warnings} warning(s)[/green]")
                        console.print()
                elif verbose or format == "table":
                    console.print(f"📚 [bold]Knowledge[/bold] [dim](no directory found)[/dim]\n")
        
        # Collect all target files
        all_target_files = []
        for files in category_files.values():
            all_target_files.extend(files)
        
        # Print detailed issues if requested
        if format == "table" and all_target_files:
            target_file_paths = {str(f.resolve()) for f in all_target_files}
            target_relative_paths = {str(f.relative_to(repo_path)) for f in all_target_files}
            
            filtered_issues = []
            for issue in all_issues:
                if not issue.file_path:
                    continue
                issue_path_abs = str(Path(issue.file_path).resolve())
                issue_path_rel = issue.file_path
                
                if (issue_path_abs in target_file_paths or issue_path_rel in target_relative_paths):
                    filtered_issues.append(issue)
            
            if filtered_issues:
                from rich.table import Table
                from collections import defaultdict
                
                issues_by_file = defaultdict(list)
                for issue in filtered_issues:
                    if not issue.file_path:
                        file_key = "Unknown"
                    else:
                        try:
                            issue_path = Path(issue.file_path)
                            if issue_path.is_absolute():
                                file_key = str(issue_path.relative_to(repo_path))
                            else:
                                file_key = str(issue_path)
                        except (ValueError, OSError):
                            file_key = str(issue.file_path)
                    
                    issues_by_file[file_key].append(issue)
                
                for file_key, file_issues in issues_by_file.items():
                    if file_key == "Unknown":
                        display_path = "Unknown"
                    else:
                        file_path = repo_path / file_key
                        display_path = str(_relpath(file_path))
                    
                    table = Table(title=f"[bold red]Issues in[/bold red] [cyan]{display_path}[/cyan]")
                    table.add_column("Line", style="yellow", justify="right", min_width=6)
                    table.add_column("Validator", style="cyan", min_width=15)
                    table.add_column("Severity", style="magenta", min_width=8)
                    table.add_column("Message", min_width=40)
                    table.add_column("Auto Fix", style="green", justify="center", min_width=8)
                    
                    sorted_issues = sorted(file_issues, key=lambda x: x.line_number or 0)
                    
                    for issue in sorted_issues:
                        line_str = str(issue.line_number) if issue.line_number else "-"
                        validator_name = issue.validator or issue.check_type or "Unknown"
                        clean_severity = str(issue.severity).replace("ValidationSeverity.", "")
                        
                        severity_style = {
                            "ERROR": "bold red",
                            "WARNING": "yellow", 
                            "INFO": "blue"
                        }.get(clean_severity, "white")
                        
                        fix_indicator = "✓" if issue.fixable else "✗"
                        fix_style = "green" if issue.fixable else "dim"
                        formatted_message = _format_message_with_emoji_shorthands(issue.message)
                        
                        table.add_row(
                            line_str,
                            validator_name,
                            f"[{severity_style}]{clean_severity}[/{severity_style}]",
                            formatted_message,
                            f"[{fix_style}]{fix_indicator}[/{fix_style}]"
                        )
                    
                    console.print(table)
                    console.print()
        
        # Final summary
        total_files = len(all_target_files)
        console.print(f"[bold]Summary:[/bold] {total_files} file(s), {total_errors} error(s), {total_warnings} warning(s)")
        
        if profile:
            console.print()
            validator.print_performance_summary()
        
        # Exit code
        if total_errors > 0:
            console.print("\n[bold red]❌ Validation failed[/bold red]")
            raise typer.Exit(1)
        elif total_warnings > 0 and strict:
            console.print("\n[bold yellow]⚠️ Validation failed (strict mode)[/bold yellow]")
            raise typer.Exit(1)
        else:
            console.print("\n[bold green]✅ Validation passed[/bold green]")
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@docs.command()
def fix(
    path: str = typer.Argument(
        ".",
        help="Path to repository to fix"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be fixed without making changes"
    ),
    pattern: Optional[List[str]] = typer.Option(
        None,
        "--pattern",
        help="Glob pattern for files to fix (can be used multiple times, default: from settings.json or **/*.md)"
    ),
    ignore: Optional[List[str]] = typer.Option(
        None,
        "--ignore",
        help="Glob pattern for files to ignore (can be used multiple times)"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show files being processed"
    ),
    fix_code_blocks: bool = typer.Option(
        False,
        "--fix-code-blocks",
        help="Add missing language specifiers to code blocks"
    ),
    fix_headers: bool = typer.Option(
        False,
        "--fix-headers",
        help="Fix header hierarchy (skip levels)"
    ),
    regenerate_toc: bool = typer.Option(
        False,
        "--regenerate-toc",
        help="Regenerate Table of Contents from headers"
    ),
    default_language: str = typer.Option(
        "text",
        "--default-language",
        help="Default language for code blocks (when --fix-code-blocks)"
    ),
) -> None:
    """Fix common documentation issues (auto-correction).
    
    Automatically corrects:
    - Missing emoji prefixes on headers and links (default behavior)
    - Trailing whitespace (default behavior)
    - Inconsistent list markers (default behavior)
    - Table of Contents (default behavior if enabled)
    
    AST-based fixers (optional):
    - --fix-code-blocks: Add language specifiers to code blocks
    - --fix-headers: Fix header hierarchy skip levels
    - --regenerate-toc: Regenerate TOC from document headers
    
    Use --dry-run to preview changes without applying them.
    Uses configurable patterns from settings.json for file discovery.
    """
    try:
        resolved_path = Path(path).resolve()
        
        if not resolved_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        # Determine if we're fixing a single file or directory
        is_single_file = resolved_path.is_file()
        repo_path = resolved_path.parent if is_single_file else resolved_path
        
        # Display pattern info
        if is_single_file:
            pattern_str = resolved_path.name
        elif pattern:
            pattern_str = ", ".join(pattern)
        else:
            # Use configurable pattern if not specified
            default_pattern = get_docs_default_pattern(repo_path)
            pattern_str = default_pattern
        
        # Print header
        console.print(
            f"\n🔧 [bold]Auto-Fix Documentation[/bold] - "
            f"{'[bold yellow]DRY-RUN[/bold yellow]' if dry_run else '[green]APPLY[/green]'}"
        )
        console.print(f"   Path: {_relpath(resolved_path)}")
        console.print(f"   Pattern: {pattern_str}")
        
        # Initialize fixer orchestrator
        orchestrator = DocsFixerOrchestrator(repo_path)
        
        # Initialize AST-based fixer if needed
        ast_fixer = None
        use_ast_fixers = fix_code_blocks or fix_headers or regenerate_toc
        if use_ast_fixers:
            ast_fixer = MarkdownFixer()
        
        # Handle single file case
        if is_single_file:
            if not resolved_path.suffix == ".md":
                console.print(f"[bold yellow]Warning:[/bold yellow] Not a markdown file: {path}")
                raise typer.Exit(0)
            
            if verbose:
                _print_file_list([resolved_path], repo_path, "File to process")
            
            # Process single file
            summary = orchestrator.fix_file(resolved_path, dry_run=dry_run)
            summaries = [summary] if summary else []
        else:
            # Directory case - handle patterns
            if verbose:
                if pattern or ignore:
                    md_files = get_markdown_files_with_patterns(
                        repo_path,
                        include_patterns=pattern,
                        ignore_patterns=ignore
                    )
                else:
                    md_files = get_markdown_files(repo_path)
                _print_file_list(md_files, repo_path, "Files to process")
            
            # Fix all markdown files (orchestrator expects single pattern string or None)
            # Convert pattern list to single pattern if needed for orchestrator compatibility
            if pattern and len(pattern) == 1:
                pattern_for_orchestrator = pattern[0]
            else:
                # For multiple patterns, use default and filter later
                pattern_for_orchestrator = None if not pattern else "**/*.md"
            
            # Get filtered files if patterns/ignore specified
            if pattern or ignore:
                filtered_files = get_markdown_files_with_patterns(
                    repo_path,
                    include_patterns=pattern,
                    ignore_patterns=ignore
                )
                # Process only filtered files
                summaries = []
                for file_path in filtered_files:
                    summary = orchestrator.fix_file(file_path, dry_run=dry_run)
                    summaries.append(summary)
            else:
                # Fix all markdown files using orchestrator's default pattern
                summaries = orchestrator.fix_directory(
                    repo_path,
                    pattern=pattern_for_orchestrator,
                    dry_run=dry_run,
                    recursive=True,
                )
        
        if not summaries:
            console.print("[yellow]No markdown files found matching pattern[/yellow]")
            return
        
        # Apply AST-based fixers if requested
        if use_ast_fixers:
            console.print(f"\n[bold]Applying AST-based fixes...[/bold]")
            
            # Get list of files to process
            if is_single_file:
                files_to_fix = [resolved_path]
            elif pattern or ignore:
                files_to_fix = get_markdown_files_with_patterns(
                    repo_path,
                    include_patterns=pattern,
                    ignore_patterns=ignore
                )
            else:
                files_to_fix = get_markdown_files(repo_path)
            
            ast_results = []
            for file_path in files_to_fix:
                file_results = []
                
                if fix_code_blocks:
                    result = ast_fixer.fix_missing_language(
                        file_path,
                        default_language=default_language,
                        dry_run=dry_run
                    )
                    file_results.append(("Code Blocks", result))
                
                if fix_headers:
                    result = ast_fixer.fix_header_hierarchy(
                        file_path,
                        dry_run=dry_run
                    )
                    file_results.append(("Headers", result))
                
                if regenerate_toc:
                    result = ast_fixer.regenerate_toc(
                        file_path,
                        dry_run=dry_run
                    )
                    file_results.append(("TOC", result))
                
                # Print results for this file
                any_changes = any(r[1].changes_made > 0 for r in file_results)
                if any_changes:
                    console.print(
                        f":check_mark: [cyan]{file_path.relative_to(repo_path)}[/cyan]"
                    )
                    for fix_type, result in file_results:
                        if result.changes_made > 0:
                            console.print(f"  - {fix_type}: {result.message}")
                
                ast_results.append((file_path, file_results))
        
        # Print results per file
        files_with_fixes = 0
        for summary in summaries:
            if summary.total_fixes > 0:
                files_with_fixes += 1
                status = ":check_mark:" if not summary.has_errors() else ":cross_mark:"
                console.print(
                    f"{status} [cyan]{summary.file_path.relative_to(repo_path)}[/cyan] "
                    f"- {summary.total_fixes} fix(es)"
                )
                
                for result in summary.results:
                    if result.fixed_count > 0:
                        console.print(
                            f"  - {result.fixer_name}: {result.fixed_count}"
                        )
                    if result.error:
                        console.print(f"  - [bold red]Error:[/bold red] {result.error}")
        
        # Print summary
        summary_stats = orchestrator.get_summary(summaries)
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Files processed: {summary_stats['total_files']}")
        console.print(f"  Files with fixes: {summary_stats['files_with_fixes']}")
        console.print(f"  Total fixes: {summary_stats['total_fixes']}")

        if orchestrator.timings:
            top_fixers = sorted(
                orchestrator.timings.items(),
                key=lambda x: x[1],
                reverse=True
            )[:3]
            total_time = sum(orchestrator.timings.values())
            console.print(
                "[dim]Timings (s): "
                + ", ".join(f"{name}={t:.3f}" for name, t in top_fixers)
                + f" | total={total_time:.3f}[/dim]"
            )
        
        if summary_stats['fixes_by_fixer']:
            console.print(f"  Fixes by fixer:")
            for fixer_name, count in summary_stats['fixes_by_fixer'].items():
                console.print(f"    - {fixer_name}: {count}")
        
        # Show directory statistics after summary
        if verbose and summaries:
            # Get list of processed files from summaries
            processed_files = [s.file_path for s in summaries]
            _print_directory_stats(processed_files, repo_path)
        
        # Final status
        if summary_stats['total_fixes'] > 0:
            if dry_run:
                console.print(
                    f"\n[bold green]✅ Preview complete[/bold green] - "
                    f"{summary_stats['total_fixes']} fix(es) would be applied"
                )
                console.print(
                    "[yellow]Run without --dry-run to apply fixes[/yellow]"
                )
            else:
                console.print(
                    f"\n[bold green]✅ Fixes applied[/bold green] - "
                    f"{summary_stats['total_fixes']} correction(s) made"
                )
        else:
            console.print("[green]✅ No fixes needed[/green]")
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)



# Helper Functions for Variable Substitution
# ============================================================================


def _load_org_config(repo_path: Path) -> Optional[OrgConfig]:
    """Load organization config.
    
    Args:
        repo_path: Path to repository
        
    Returns:
        OrgConfig or None if not found
    """
    try:
        org_config_path = get_org_config_path(repo_path)
        if org_config_path and org_config_path.exists():
            import json
            data = json.loads(org_config_path.read_text())
            return OrgConfig.model_validate(data)
    except Exception as e:
        console.print(f"[yellow]Warning:[/yellow] Could not load org config: {e}")
    return None


def _load_repo_config(repo_path: Path) -> Optional[RepoConfig]:
    """Load repository config.
    
    Args:
        repo_path: Path to repository
        
    Returns:
        RepoConfig or None if not found
    """
    try:
        repo_config_path = get_repo_config_path(repo_path)
        if repo_config_path and repo_config_path.exists():
            import json
            data = json.loads(repo_config_path.read_text())
            return RepoConfig.model_validate(data)
    except Exception as e:
        console.print(f"[yellow]Warning:[/yellow] Could not load repo config: {e}")
    return None


def _get_markdown_files(repo_path: Path, pattern: Optional[str] = None) -> List[Path]:
    """Get markdown files in repository using configurable patterns.
    
    Args:
        repo_path: Path to repository
        pattern: Optional glob pattern to filter files (overrides default)
        
    Returns:
        List of markdown file paths
    """
    files = []
    
    # Common directories to skip
    skip_dirs = {".git", ".venv", "venv", "node_modules", "__pycache__", ".chimera-lab"}
    
    # Use configurable pattern if none provided
    if pattern is None:
        pattern = get_docs_default_pattern(repo_path)
    
    # Use rglob with the pattern
    for md_file in repo_path.glob(pattern):
        # Skip if not a file
        if not md_file.is_file():
            continue
            
        # Skip if in excluded directory
        if any(part in skip_dirs for part in md_file.parts):
            continue
        
        files.append(md_file)
    
    return sorted(files)


# ============================================================================
# Headers Validation Commands
# ============================================================================

@headers_app.command()
def validate(
    file: str = typer.Argument(..., help="Path to markdown file to validate"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed validation information"),
    show_valid: bool = typer.Option(False, "--show-valid", help="Show valid headers as well as errors")
) -> None:
    """Validate typed headers in a specific markdown file.
    
    Validates all H2 headers in the specified file against the typed headers registry.
    Shows line-by-line validation with errors, warnings, and suggestions.
    
    Validation checks:
    - Headers must be from typed registry (if enforce_typed_headers=true)
    - Headers must have emoji prefix (if require_emoji_prefix=true)
    - Custom headers must match patterns (if allow_custom_headers=true)
    
    Configuration is loaded from:
    - Template: repository.template/.chimera-lab/settings.json
    - Organization: org/.chimera-lab/settings.json
    - Repository: repo/.chimera-lab/settings.json
    
    Example:
        cmr docs headers validate README.md
        cmr docs headers validate docs/guide.md --verbose
        cmr docs headers validate README.md --show-valid
    """
    try:
        from pathlib import Path
        from cmrlab.validators.typed_headers import TypedHeaderValidator
        from cmrlab.core.path_resolver import PathResolver
        from cmrlab.core.markdown_ast import MarkdownASTParser
        from cmrlab.core.ast_cache import get_ast_cache
        from rich.table import Table
        
        # Resolve file path
        file_path = Path(file).resolve()
        
        if not file_path.exists():
            console.print(f"[bold red]Error:[/bold red] File not found: {file}")
            raise typer.Exit(1)
        
        if not file_path.suffix == ".md":
            console.print(f"[bold yellow]Warning:[/bold yellow] Not a markdown file: {file}")
            raise typer.Exit(1)
        
        # Find repository root
        repo_path = PathResolver.find_repo_root(start_path=file_path.parent)
        
        console.print(f"\n[bold]Header Validation[/bold]")
        console.print(f"File: [cyan]{file_path.relative_to(repo_path)}[/cyan]")
        
        # Create validator
        validator = TypedHeaderValidator(repo_path)
        
        # Show configuration if verbose
        if verbose:
            config = validator._header_config
            console.print(f"\n[bold]Configuration:[/bold]")
            console.print(f"  enforce_typed_headers: [yellow]{config.enforce_typed_headers}[/yellow]")
            console.print(f"  require_emoji_prefix: [yellow]{config.require_emoji_prefix}[/yellow]")
            console.print(f"  allow_custom_headers: [yellow]{config.allow_custom_headers}[/yellow]")
        
        # Parse file and get headers
        parser = MarkdownASTParser()
        cache = get_ast_cache()
        content = file_path.read_text(encoding='utf-8')
        tokens = cache.get_or_parse(file_path, content, parser)
        headers = parser.extract_headers(tokens)
        h2_headers = [h for h in headers if h.level == 2]
        
        console.print(f"\nFound [cyan]{len(h2_headers)}[/cyan] H2 headers\n")
        
        # Validate file
        issues = validator.validate_file(file_path)
        
        # Create results table
        table = Table(title="Header Validation Results")
        table.add_column("Line", style="yellow", justify="right", min_width=6)
        table.add_column("Header", style="cyan", min_width=30)
        table.add_column("Status", justify="center", min_width=10)
        table.add_column("Message", min_width=40)
        
        # Map issues by line
        issues_by_line = {issue.line_number: issue for issue in issues}
        
        # Show all headers with their validation status
        for header in h2_headers:
            if header.line in issues_by_line:
                issue = issues_by_line[header.line]
                status = "[red]✗ ERROR[/red]"
                message = issue.message
            else:
                status = "[green]✓ VALID[/green]"
                message = "Header is valid"
                
                # Skip valid headers unless --show-valid
                if not show_valid:
                    continue
            
            # Clean header text for display
            header_text = header.text[:50] + "..." if len(header.text) > 50 else header.text
            
            table.add_row(
                str(header.line),
                header_text,
                status,
                message
            )
        
        console.print(table)
        
        # Summary
        error_count = len(issues)
        valid_count = len(h2_headers) - error_count
        
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Valid: [green]{valid_count}[/green]")
        console.print(f"  Errors: [red]{error_count}[/red]")
        
        if error_count > 0:
            console.print(f"\n[bold yellow]Validation failed with {error_count} error(s)[/bold yellow]")
            raise typer.Exit(1)
        else:
            console.print(f"\n[bold green]✓ All headers are valid![/bold green]")
        
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        import traceback
        if verbose:
            traceback.print_exc()
        raise typer.Exit(1)


@headers_app.command()
def list_typed() -> None:
    """List all available typed headers from the registry.
    
    Shows all 31 typed headers that can be used in markdown documents,
    including their emoji, type (Fixed/Variable), and description.
    
    Fixed headers: Exact match required (e.g., "Overview", "References")
    Variable headers: Pattern match (e.g., "Step: Configure", "Guide: Setup")
    
    Example:
        cmr docs headers list-typed
        cmr docs headers list-typed | grep Variable
    """
    try:
        from cmrlab.core.typed_headers import TYPED_HEADERS, ContentType
        from rich.table import Table
        
        console.print("\n[bold]Typed Headers Registry[/bold]\n")
        
        # Create table
        table = Table(title=f"All {len(TYPED_HEADERS)} Typed Headers")
        table.add_column("Name", style="cyan", min_width=25)
        table.add_column("Shortcode", style="yellow", justify="left", min_width=20)
        table.add_column("Emoji", justify="center", min_width=8)
        table.add_column("Type", style="magenta", min_width=10)
        table.add_column("Description", min_width=40)
        
        # Sort headers by name
        sorted_headers = sorted(TYPED_HEADERS.items(), key=lambda x: x[0])
        
        # Add rows
        for name, header in sorted_headers:
            type_str = header.content_type.value
            type_color = "green" if type_str == "Variable" else "blue"
            
            # Get shortcode without colons (e.g., "book" instead of ":book:")
            shortcode_text = header.shortcode.strip(':')
            
            table.add_row(
                name,
                shortcode_text,
                header.shortcode,  # Com : para ser renderizado (e.g., ":telescope:")
                f"[{type_color}]{type_str}[/{type_color}]",
                header.description
            )
        
        console.print(table)
        
        # Show stats
        fixed_count = sum(1 for h in TYPED_HEADERS.values() if h.content_type == ContentType.FIXED)
        variable_count = sum(1 for h in TYPED_HEADERS.values() if h.content_type == ContentType.VARIABLE)
        
        console.print(f"\n[bold]Statistics:[/bold]")
        console.print(f"  Total: [cyan]{len(TYPED_HEADERS)}[/cyan]")
        console.print(f"  Fixed: [blue]{fixed_count}[/blue]")
        console.print(f"  Variable: [green]{variable_count}[/green]")
        
        console.print(f"\n[bold]Usage:[/bold]")
        console.print("  Fixed headers: Use exact name with emoji (e.g., '🔭 Overview')")
        console.print("  Variable headers: Add custom text after colon (e.g., '🧭 Step: Configure Database')")
        console.print()
        
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


# ============================================================================
# Templates Subgroup (Template-based documentation operations)
# ============================================================================

templates_app = typer.Typer(help="Template-based documentation operations")


@templates_app.command(name="format")
def templates_format(
    path: str = typer.Argument(".", help="Path to repository or specific markdown file"),
    pattern: Optional[str] = typer.Option(None, "--pattern", "-p", help="Glob pattern to filter files (e.g., 'README.md', 'docs/*.md')"),
    backup: bool = typer.Option(True, "--backup/--no-backup", help="Create .bak files before modifying"),
    force: bool = typer.Option(False, "--force", "-f", help="Apply even if unresolved variables exist"),
) -> None:
    """Apply variable substitution to markdown files.
    
    Substitutes variables with values from org and repo configs:
    - {org.org_name} → Organization name
    - {repo.description} → Repository description
    - {org.contact_email} → Organization contact email
    
    Examples:
        cmr docs format apply
        cmr docs format apply --pattern "README.md"
        cmr docs format apply --pattern "docs/*.md" --no-backup
    """
    try:
        repo_path = Path(path).resolve()
        
        # Determine if path is file or directory
        if repo_path.is_file():
            files_to_process = [repo_path]
            repo_root = repo_path.parent
            while repo_root.parent != repo_root:
                if (repo_root / ".chimera-lab").exists():
                    break
                repo_root = repo_root.parent
        else:
            repo_root = repo_path
            files_to_process = _get_markdown_files(repo_path, pattern)
        
        if not files_to_process:
            console.print("[yellow]No markdown files found[/yellow]")
            raise typer.Exit(0)
        
        # Load configs
        org_config = _load_org_config(repo_root)
        repo_config = _load_repo_config(repo_root)
        
        if not org_config:
            console.print("[bold red]Error:[/bold red] Could not load org config")
            console.print("Run 'cmr config org init' to create organization config")
            raise typer.Exit(1)
        
        # Create context
        context = VariableContext.from_configs(org_config, repo_config, dict(os.environ))
        
        # Process files
        console.print(f"\n[bold]Applying Variable Substitution[/bold]")
        console.print(f"Repository: {repo_root.name}")
        console.print(f"Files: {len(files_to_process)}\n")
        
        modified_count = 0
        skipped_count = 0
        error_count = 0
        total_resolved = 0
        total_unresolved = 0
        
        for file_path in files_to_process:
            try:
                # Read file
                content = file_path.read_text()
                
                # Substitute variables
                result = substitute_text(content, context)
                
                total_resolved += result.variables_resolved
                total_unresolved += result.variables_unresolved
                
                # Check if file would change
                if result.substituted_text == content:
                    skipped_count += 1
                    continue
                
                # Check for unresolved variables
                if result.variables_unresolved > 0 and not force:
                    console.print(
                        f"[yellow]⚠️  Skipped:[/yellow] {file_path.relative_to(repo_root)} "
                        f"({result.variables_unresolved} unresolved variables)"
                    )
                    for var in result.unresolved_variables:
                        console.print(f"    - {var.raw}")
                    skipped_count += 1
                    continue
                
                # Create backup if requested
                if backup:
                    backup_path = file_path.with_suffix(file_path.suffix + ".bak")
                    backup_path.write_text(content)
                
                # Write modified content
                file_path.write_text(result.substituted_text)
                
                console.print(
                    f"[green]✔️  Modified:[/green] {file_path.relative_to(repo_root)} "
                    f"({result.variables_resolved} variables)"
                )
                modified_count += 1
            
            except Exception as e:
                console.print(
                    f"[bold red]✖️  Error:[/bold red] {file_path.relative_to(repo_root)}: {e}"
                )
                error_count += 1
        
        # Summary
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Modified: {modified_count}")
        console.print(f"  Skipped:  {skipped_count}")
        console.print(f"  Errors:   {error_count}")
        console.print(f"  Variables resolved: {total_resolved}")
        if total_unresolved > 0:
            console.print(f"  [yellow]Variables unresolved: {total_unresolved}[/yellow]")
        
        if error_count > 0:
            raise typer.Exit(1)
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@templates_app.command()
def preview(
    path: str = typer.Argument(".", help="Path to repository or specific markdown file"),
    pattern: Optional[str] = typer.Option(None, "--pattern", "-p", help="Glob pattern to filter files"),
    show_changes: bool = typer.Option(True, "--changes/--no-changes", help="Show detailed changes"),
) -> None:
    """Preview variable substitution without modifying files.
    
    Shows what would change if 'apply' command were run.
    Useful for reviewing changes before applying them.
    
    Examples:
        cmr docs format preview
        cmr docs format preview --pattern "README.md"
        cmr docs format preview --no-changes
    """
    try:
        repo_path = Path(path).resolve()
        
        # Determine if path is file or directory
        if repo_path.is_file():
            files_to_process = [repo_path]
            repo_root = repo_path.parent
            while repo_root.parent != repo_root:
                if (repo_root / ".chimera-lab").exists():
                    break
                repo_root = repo_root.parent
        else:
            repo_root = repo_path
            files_to_process = _get_markdown_files(repo_path, pattern)
        
        if not files_to_process:
            console.print("[yellow]No markdown files found[/yellow]")
            raise typer.Exit(0)
        
        # Load configs
        org_config = _load_org_config(repo_root)
        repo_config = _load_repo_config(repo_root)
        
        if not org_config:
            console.print("[bold red]Error:[/bold red] Could not load org config")
            raise typer.Exit(1)
        
        # Create context
        context = VariableContext.from_configs(org_config, repo_config, dict(os.environ))
        
        # Process files
        console.print(f"\n[bold]Variable Substitution Preview[/bold]")
        console.print(f"Repository: {repo_root.name}")
        console.print(f"Files: {len(files_to_process)}\n")
        
        would_modify = 0
        would_skip = 0
        total_changes = 0
        total_unresolved = 0
        
        for file_path in files_to_process:
            try:
                # Read file
                content = file_path.read_text()
                
                # Substitute variables
                result = substitute_text(content, context)
                
                # Check if file would change
                if result.substituted_text == content:
                    would_skip += 1
                    continue
                
                would_modify += 1
                total_changes += result.variables_resolved
                total_unresolved += result.variables_unresolved
                
                console.print(
                    f"[cyan]📝 {file_path.relative_to(repo_root)}[/cyan]"
                )
                console.print(
                    f"   Variables: {result.variables_resolved} resolved, "
                    f"{result.variables_unresolved} unresolved"
                )
                
                if show_changes and result.variables_unresolved > 0:
                    console.print("   [yellow]Unresolved:[/yellow]")
                    for var in result.unresolved_variables:
                        console.print(f"     - {var.raw}")
                
                console.print()
            
            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {file_path.relative_to(repo_root)}: {e}")
        
        # Summary
        console.print(f"[bold]Preview Summary:[/bold]")
        console.print(f"  Would modify: {would_modify} files")
        console.print(f"  Would skip:   {would_skip} files")
        console.print(f"  Total changes: {total_changes} variables")
        if total_unresolved > 0:
            console.print(f"  [yellow]Total unresolved: {total_unresolved} variables[/yellow]")
            console.print("\n[yellow]💡 Use --force with 'apply' to proceed with unresolved variables[/yellow]")
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@templates_app.command()
def validate(
    path: str = typer.Argument(".", help="Path to repository or specific markdown file"),
    pattern: Optional[str] = typer.Option(None, "--pattern", "-p", help="Glob pattern to filter files"),
    strict: bool = typer.Option(False, "--strict", help="Exit with error if any undefined variables found"),
) -> None:
    """Validate variables in markdown files without modifying them.
    
    Checks that all variables can be resolved from configs.
    Reports undefined variables and invalid syntax.
    
    Examples:
        cmr docs format validate
        cmr docs format validate --pattern "docs/*.md"
        cmr docs format validate --strict
    """
    try:
        repo_path = Path(path).resolve()
        
        # Determine if path is file or directory
        if repo_path.is_file():
            files_to_process = [repo_path]
            repo_root = repo_path.parent
            while repo_root.parent != repo_root:
                if (repo_root / ".chimera-lab").exists():
                    break
                repo_root = repo_root.parent
        else:
            repo_root = repo_path
            files_to_process = _get_markdown_files(repo_path, pattern)
        
        if not files_to_process:
            console.print("[yellow]No markdown files found[/yellow]")
            raise typer.Exit(0)
        
        # Load configs
        org_config = _load_org_config(repo_root)
        repo_config = _load_repo_config(repo_root)
        
        if not org_config:
            console.print("[bold red]Error:[/bold red] Could not load org config")
            raise typer.Exit(1)
        
        # Create context
        context = VariableContext.from_configs(org_config, repo_config, dict(os.environ))
        
        # Process files
        console.print(f"\n[bold]Validating Variables[/bold]")
        console.print(f"Repository: {repo_root.name}")
        console.print(f"Files: {len(files_to_process)}\n")
        
        files_with_issues = 0
        total_variables = 0
        total_undefined = 0
        all_undefined = set()
        
        for file_path in files_to_process:
            try:
                # Read file
                content = file_path.read_text()
                
                # Find and validate variables
                result = substitute_text(content, context)
                
                total_variables += result.variables_found
                
                if result.variables_unresolved > 0:
                    files_with_issues += 1
                    total_undefined += result.variables_unresolved
                    
                    console.print(f"[yellow]⚠️  {file_path.relative_to(repo_root)}[/yellow]")
                    console.print(f"   Undefined variables: {result.variables_unresolved}")
                    
                    for var in result.unresolved_variables:
                        all_undefined.add(f"{var.scope.value}.{var.path}")
                        console.print(f"     - {var.raw}")
                    
                    console.print()
            
            except Exception as e:
                console.print(f"[bold red]Error:[/bold red] {file_path.relative_to(repo_root)}: {e}")
                files_with_issues += 1
        
        # Summary
        console.print(f"[bold]Validation Summary:[/bold]")
        console.print(f"  Files checked: {len(files_to_process)}")
        console.print(f"  Files with issues: {files_with_issues}")
        console.print(f"  Total variables: {total_variables}")
        console.print(f"  Undefined variables: {total_undefined}")
        
        if all_undefined:
            console.print(f"\n[yellow]Undefined variable paths:[/yellow]")
            for path in sorted(all_undefined):
                console.print(f"  - {path}")
        
        if files_with_issues == 0:
            console.print("\n[green]✅ All variables are valid[/green]")
        elif strict:
            console.print("\n[bold red]❌ Validation failed (--strict mode)[/bold red]")
            raise typer.Exit(1)
        else:
            console.print("\n[yellow]⚠️  Some variables are undefined[/yellow]")
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


@templates_app.command(name="apply-rules")
def apply_template_rules(
    path: str = typer.Argument(
        ".",
        help="Path to repository"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview changes without writing to disk"
    ),
) -> None:
    """Apply template-specific validation rules to .chimera-lab/meta.json.
    
    Automatically adds a 'validation' section to meta.json based on the
    repository's template type. This enables template-aware validation
    for all cmr docs commands.
    
    Examples:
        cmr docs templates apply-rules
        cmr docs templates apply-rules --dry-run
    """
    try:
        repo_path = Path(path).resolve()
        
        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)
        
        meta_path = repo_path / ".chimera-lab" / "meta.json"
        
        if not meta_path.exists():
            console.print(
                f"[bold red]Error:[/bold red] "
                f".chimera-lab/meta.json not found at {repo_path}"
            )
            raise typer.Exit(1)
        
        console.print(
            f"\n✍️  [bold]Apply Validation Rules[/bold] - "
            f"{'[bold yellow]DRY-RUN[/bold yellow]' if dry_run else '[green]APPLY[/green]'}"
        )
        console.print(f"   Repository: {repo_path.name}")
        console.print(f"   Meta file: .chimera-lab/meta.json\n")
        
        # Apply validation rules
        changed = add_validation_to_meta(repo_path, dry_run=dry_run)
        
        if changed:
            console.print(
                "[bold green]✅ Validation rules added[/bold green] "
                "to .chimera-lab/meta.json"
            )
            if dry_run:
                console.print(
                    "[yellow]Run without --dry-run to apply changes[/yellow]"
                )
        else:
            console.print(
                "[blue]ℹ️ [/blue] Validation rules already up-to-date"
            )
    
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)


# ============================================================================
# Register templates subgroup to docs
# ============================================================================

docs.add_typer(templates_app, name="templates")
