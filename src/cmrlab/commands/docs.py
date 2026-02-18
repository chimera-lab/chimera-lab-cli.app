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

from cmrlab.utils.template_rules import add_validation_to_meta
from cmrlab.core.file_filter import get_markdown_files, get_markdown_files_with_patterns
from cmrlab.utils.console import console
from cmrlab.core.template_config import TemplateConfig
from cmrlab.core.document_processor import DocumentProcessor
from cmrlab.core.rule_factory import create_all_rules, create_rules_by_category, list_available_rules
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

    Uses centralized emoji conversion from cmrlab.utils.emoji module.

    Args:
        message: Original message text

    Returns:
        Formatted message with emoji shorthands
    """
    import emoji as emoji_lib
    from cmrlab.utils.emoji import emoji_to_shortcode

    # Build emoji to shorthand mapping dynamically
    emoji_to_shorthand = {}

    # Extract all emojis from the message
    for char_data in emoji_lib.emoji_list(message):
        emoji_char = char_data['emoji']
        shortcode = emoji_to_shortcode(emoji_char)
        if shortcode:
            # Remove colons for display (e.g., :dart: -> dart)
            shorthand = shortcode.strip(':')
            emoji_to_shorthand[emoji_char] = shorthand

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
from cmrlab.commands.skills import app as skills_app

# Create headers subgroup for header validation commands
headers_app = typer.Typer(help="Header validation commands")

# Add subgroups to docs
docs.add_typer(agents_app, name="agents")
docs.add_typer(headers_app, name="headers")
docs.add_typer(knowledge_app, name="knowledge")
docs.add_typer(prompts_app, name="prompts")
docs.add_typer(skills_app, name="skills")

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
        help="Category to list: all, docs, skills, agents, prompts, knowledge"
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
    ignore_new: bool = typer.Option(
        False, "--ignore-new",
        help="Suppress list of new files not from template"
    ),
) -> None:
    """List documentation files by category.

    Categories:
    - all: All documentation files (default)
    - docs: General documentation (README, policies, etc.)
    - skills: Agent skills (SKILL.md in .github/skills/)
    - agents: AI agent files (*.agent.md)
    - prompts: Prompt templates (*.prompt.md)
    - knowledge: Knowledge base files (*.knowledge.md)

    Shows new files (not from template) by default unless --ignore-new is used.

    Examples:
      cmr docs list                    # List all categories + new files
      cmr docs list -c agents          # List only agents
      cmr docs list -c docs --verbose  # List docs with details
      cmr docs list --org-only         # Show only org defaults
      cmr docs list -f json            # Output as JSON
      cmr docs list --ignore-new       # Suppress new files list
    """
    try:
        from pathlib import Path
        from rich.table import Table
        import json
        from cmrlab.core.path_resolver import PathResolver
        from cmrlab.commands.agents import get_org_agents_dir, get_repo_agents_dir
        from cmrlab.commands.prompts import get_org_prompts_dir, get_repo_prompts_dir
        from cmrlab.core.path_resolver import PathResolver

        repo_path = Path(path).resolve()

        if not repo_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)

        if not repo_path.is_dir():
            console.print(f"[bold red]Error:[/bold red] Not a directory: {path}")
            raise typer.Exit(1)

        # Validate category
        valid_categories = ["all", "docs", "skills", "agents", "prompts", "knowledge"]
        if category not in valid_categories:
            console.print(f"[bold red]Error:[/bold red] Invalid category: {category}")
            console.print(f"Valid categories: {', '.join(valid_categories)}")
            raise typer.Exit(1)

        # Get org and repo roots for agents/prompts/knowledge
        try:
            org_root = PathResolver.get_org_path()
            repo_root = PathResolver.get_repo_path()
        except Exception:
            org_root = None
            repo_root = repo_path

        # Load template files for source tracking
        template_files_set = set()
        try:
            from cmrlab.core.metadata import get_template_from_metadata
            from cmrlab.utils.patterns import get_all_template_patterns

            template_name = get_template_from_metadata(repo_path)
            if template_name:
                template_dir = None
                # Check local template submodule first (.chimera-lab/.template)
                local_template = repo_path / ".chimera-lab" / ".template"
                if local_template.exists():
                    template_dir = local_template
                elif org_root:
                    # Fallback to org template (only if local doesn't exist)
                    org_template = org_root / "template.topic" / template_name
                    if org_template.exists():
                        template_dir = org_template
                    else:
                        org_template = org_root / template_name
                        if org_template.exists():
                            template_dir = org_template

                if template_dir:
                    patterns = get_all_template_patterns(repo_path, include_github=True)
                    for pattern in patterns:
                        for item in template_dir.glob(pattern):
                            if item.is_file():
                                template_files_set.add(item.relative_to(template_dir))
        except Exception:
            pass  # No template or error loading

        results = {}

        # === DOCS CATEGORY ===
        if category in ["all", "docs"]:
            md_files = get_markdown_files(repo_path)
            general_docs = []
            for f in md_files:
                name = f.name.lower()
                path_str = str(f)

                # Exclude specialized doc types by filename suffix
                if (name.endswith('.agent.md') or
                    name.endswith('.knowledge.md') or
                    name.endswith('.prompt.md') or
                    name == 'skill.md'):
                    continue

                # Exclude files in specialized directories
                if any(dir_name in path_str for dir_name in ['/agents/', '/prompts/', '/skills/', '/knowledge/']):
                    continue

                general_docs.append(f)

            general_docs.sort()
            # Add source info
            docs_with_source = []
            for f in general_docs:
                try:
                    rel_path = f.relative_to(repo_path)
                    source = "Template" if rel_path in template_files_set else "Custom"
                except ValueError:
                    source = "Org"
                docs_with_source.append({"file": f, "source": source})

            results["docs"] = {
                "title": "General Documentation",
                "files": docs_with_source,
                "emoji": "📝"
            }

        # === SKILLS CATEGORY ===
        if category in ["all", "skills"]:
            org_dir = PathResolver.get_org_skills_dir() if org_only else None
            repo_dir = PathResolver.get_repo_skills_dir() if not org_only else None

            skill_files = []
            if org_dir and org_dir.exists():
                skill_files.extend(list(org_dir.rglob("*.md")))
            if repo_dir and repo_dir.exists():
                skill_files.extend(list(repo_dir.rglob("*.md")))

            skill_files.sort()
            # Add source info
            skills_with_source = []
            for f in skill_files:
                try:
                    rel_path = f.relative_to(repo_path)
                    source = "Template" if rel_path in template_files_set else "Custom"
                except ValueError:
                    source = "Org"
                skills_with_source.append({"file": f, "source": source})

            results["skills"] = {
                "title": "Skills",
                "files": skills_with_source,
                "emoji": "⚡"
            }

        # === AGENTS CATEGORY ===
        if category in ["all", "agents"]:
            org_dir = get_org_agents_dir() if org_only else None
            repo_dir = get_repo_agents_dir(create=False) if not org_only else None

            agent_files = []
            if org_dir and org_dir.exists():
                agent_files.extend(list(org_dir.rglob("*.md")))
            if repo_dir and repo_dir.exists():
                agent_files.extend(list(repo_dir.rglob("*.md")))

            agent_files.sort()
            # Add source info
            agents_with_source = []
            for f in agent_files:
                try:
                    rel_path = f.relative_to(repo_path)
                    source = "Template" if rel_path in template_files_set else "Custom"
                except ValueError:
                    source = "Org"
                agents_with_source.append({"file": f, "source": source})

            results["agents"] = {
                "title": "AI Agents",
                "files": agents_with_source,
                "emoji": "🤖"
            }

        # === PROMPTS CATEGORY ===
        if category in ["all", "prompts"]:
            org_dir = get_org_prompts_dir() if org_only else None
            repo_dir = get_repo_prompts_dir(create=False) if not org_only else None

            prompt_files = []
            if org_dir and org_dir.exists():
                prompt_files.extend(list(org_dir.rglob("*.md")))
            if repo_dir and repo_dir.exists():
                prompt_files.extend(list(repo_dir.rglob("*.md")))

            prompt_files.sort()
            # Add source info
            prompts_with_source = []
            for f in prompt_files:
                try:
                    rel_path = f.relative_to(repo_path)
                    source = "Template" if rel_path in template_files_set else "Custom"
                except ValueError:
                    source = "Org"
                prompts_with_source.append({"file": f, "source": source})

            results["prompts"] = {
                "title": "Prompt Templates",
                "files": prompts_with_source,
                "emoji": "💬"
            }

        # === KNOWLEDGE CATEGORY ===
        if category in ["all", "knowledge"]:
            # Find knowledge directories
            org_knowledge_dir = None
            repo_knowledge_dir = None

            # Only include org knowledge when --org-only is explicitly set
            if org_root and org_only:
                org_knowledge_dir = org_root / ".chimera-lab" / "knowledge"
                if not org_knowledge_dir.exists():
                    org_knowledge_dir = org_root / ".github" / "knowledge"

            if not org_only:
                # Check both possible locations
                github_knowledge = repo_root / ".github" / "knowledge"
                docs_knowledge = repo_root / "docs" / "knowledge"
                
                # Prefer .github/knowledge if it has files, otherwise use docs/knowledge
                if github_knowledge.exists() and any(github_knowledge.rglob("*.md")):
                    repo_knowledge_dir = github_knowledge
                elif docs_knowledge.exists():
                    repo_knowledge_dir = docs_knowledge

            knowledge_files = []
            if org_knowledge_dir and org_knowledge_dir.exists():
                knowledge_files.extend(list(org_knowledge_dir.rglob("*.md")))
            if repo_knowledge_dir and repo_knowledge_dir.exists():
                knowledge_files.extend(list(repo_knowledge_dir.rglob("*.md")))

            knowledge_files.sort()
            # Add source info
            knowledge_with_source = []
            for f in knowledge_files:
                try:
                    rel_path = f.relative_to(repo_path)
                    source = "Template" if rel_path in template_files_set else "Custom"
                except ValueError:
                    source = "Org"
                knowledge_with_source.append({"file": f, "source": source})

            results["knowledge"] = {
                "title": "Knowledge Base",
                "files": knowledge_with_source,
                "emoji": "📚"
            }

        # === NEW FILES (NOT FROM TEMPLATE) ===
        if not ignore_new and category == "all" and template_files_set:
            # Get all markdown files in repo
            all_md_files = get_markdown_files(repo_path)
            new_files = []

            # Find files not in template
            for f in all_md_files:
                try:
                    rel_path = f.relative_to(repo_path)
                    if rel_path not in template_files_set:
                        new_files.append(f)
                except ValueError:
                    continue

            new_files.sort()
            if new_files:
                results["new"] = {
                    "title": "New Files (Not From Template)",
                    "files": new_files,
                    "emoji": "🆕"
                }

        # === OUTPUT ===
        if format == "json":
            json_data = {}
            for cat, data in results.items():
                files_data = data["files"]
                json_data[cat] = [
                    {
                        "name": (f["file"] if isinstance(f, dict) else f).name,
                        "path": str(f["file"] if isinstance(f, dict) else f),
                        "source": f.get("source") if isinstance(f, dict) else None,
                        "size": (f["file"] if isinstance(f, dict) else f).stat().st_size if (f["file"] if isinstance(f, dict) else f).exists() else 0,
                        "modified": (f["file"] if isinstance(f, dict) else f).stat().st_mtime if (f["file"] if isinstance(f, dict) else f).exists() and verbose else None
                    }
                    for f in files_data
                ]
            console.print(json.dumps(json_data, indent=2))
        else:
            # Table output
            total_files = 0
            for cat, data in results.items():
                files_data = data["files"]
                if not files_data:
                    continue

                # Check if files have source info (dict format)
                has_source = files_data and isinstance(files_data[0], dict)

                table = Table(title=f"{data['emoji']} {data['title']}")
                table.add_column("File", style="cyan", no_wrap=False)
                table.add_column("Path", style="magenta", no_wrap=False)

                # Add Source column for categories with source info
                if has_source and cat != "new":
                    table.add_column("Source", style="yellow", no_wrap=True)

                if verbose:
                    table.add_column("Size", style="green", justify="right")
                    table.add_column("Modified", style="blue")

                for item in files_data:
                    # Handle both dict (with source) and Path objects
                    if isinstance(item, dict):
                        f = item["file"]
                        source = item["source"]
                    else:
                        f = item
                        source = None

                    try:
                        rel_path = f.relative_to(repo_path)
                    except ValueError:
                        # File outside repo (org defaults)
                        rel_path = f

                    parent = str(rel_path.parent) if rel_path.parent != Path(".") else "."

                    row_data = [f.name, parent]

                    if has_source and cat != "new":
                        # Add source indicator
                        source_indicator = ":check_mark:" if source == "Template" else ":star:"
                        row_data.append(f"{source_indicator} {source}")

                    if verbose:
                        size_kb = f.stat().st_size / 1024 if f.exists() else 0
                        size_str = f"{size_kb:.1f} KB"

                        import datetime
                        mtime = f.stat().st_mtime if f.exists() else 0
                        modified = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")

                        row_data.extend([size_str, modified])

                    table.add_row(*row_data)

                console.print(table)
                console.print(f"  [dim]{len(files_data)} file(s)[/dim]\n")
                total_files += len(files_data)

            if total_files == 0:
                console.print(f"[yellow]No files found for category: {category}[/yellow]")
            else:
                console.print(f"[bold]Total:[/bold] {total_files} file(s)")

    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        import traceback
        traceback.print_exc()
        raise typer.Exit(1)


# ============================================================================
# Quality Control Commands (check, validate, fix)
# ============================================================================

@docs.command()


def validate(
    path: str = typer.Argument(
        ".",
        help="Path to repository or file to check"
    ),
    rules: Optional[List[str]] = typer.Option(
        None,
        "--rule",
        "-r",
        help="Specific rules to run (can be used multiple times). Use 'list' to see available rules."
    ),
    category: Optional[List[str]] = typer.Option(
        None,
        "--category",
        "-c",
        help="Rule categories to run: headers, links, lists, code, toc, formatting, all"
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
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed output"
    ),
) -> None:
    """Check documentation with new single-pass architecture.

    Uses the new DocumentProcessor with unified rule system:
    - Single file read per document
    - Streaming output (issues reported as found)
    - 8 comprehensive rules covering all validation aspects

    Examples:
        cmr docs validate                              # All rules, all files
        cmr docs validate --rule header-emoji-prefix   # Specific rule
        cmr docs validate --category headers           # Headers category
        cmr docs validate --pattern "*.md"             # Specific files
        cmr docs validate README.md                    # Single file
        cmr docs validate list                         # Show available rules

    Available categories:
        headers    - Header validation (emoji, hierarchy)
        links      - Link format validation
        lists      - List numbering validation
        code       - Code block language detection
        toc        - Table of Contents generation
        tables     - GFM table structure validation
        formatting - Markdown formatting (mdformat, pymarkdownlnt)
        all        - All rules (default)
    """
    try:
        # Handle special case: list available rules
        if path == "list":
            console.print("\n[bold]Available Rules:[/bold]\n")
            for rule_id, rule_category, description in list_available_rules():
                console.print(f"  [cyan]{rule_id:<30}[/cyan] [{rule_category}] {description}")
            console.print("\n[dim]Use: cmr docs validate --rule <rule_id> or --category <category>[/dim]\n")
            return

        resolved_path = Path(path).resolve()

        if not resolved_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)

        # Determine repository root
        is_single_file = resolved_path.is_file()
        repo_path = resolved_path.parent if is_single_file else resolved_path

        # Load template config
        config = TemplateConfig(repo_path)

        # Create rules based on selection
        if rules:
            # Specific rules requested
            from cmrlab.core.rule_factory import create_rules_by_name
            rule_set = set(rules)
            selected_rules = create_rules_by_name(config, rule_set)
            rule_desc = f"{len(selected_rules)} selected rule(s)"
        elif category:
            # Category filter
            categories = set(cat.strip() for cat in category)
            selected_rules = create_rules_by_category(config, categories)
            rule_desc = f"category: {', '.join(sorted(categories))}"
        else:
            # All rules
            selected_rules = create_all_rules(config)
            rule_desc = "all rules"

        # Print header
        console.print(f"\n🔍 [bold]Documentation Check[/bold] (single-pass)")
        console.print(f"   Path: {_relpath(resolved_path)}")
        console.print(f"   Rules: {rule_desc} ({len(selected_rules)} enabled)")

        # Create processor
        processor = DocumentProcessor(selected_rules)

        # Get files to process
        if is_single_file:
            files_to_check = [resolved_path]
        elif pattern or ignore:
            files_to_check = get_markdown_files_with_patterns(
                repo_path,
                include_patterns=pattern,
                ignore_patterns=ignore
            )
        else:
            files_to_check = get_markdown_files(repo_path)

        if not files_to_check:
            console.print("[yellow]No markdown files found[/yellow]")
            return

        console.print(f"   Files: {len(files_to_check)} markdown file(s)\n")

        # Process files
        total_issues = 0
        files_with_issues = 0

        for file_path in files_to_check:
            file_issues = []

            # Process file (streaming output)
            for issue, was_fixed in processor.process_file(file_path, mode='validate'):
                file_issues.append(issue)
                total_issues += 1

                # Print issue immediately (streaming)
                if verbose:
                    rel_path = file_path.relative_to(repo_path)
                    severity_color = {
                        'ERROR': 'red',
                        'WARNING': 'yellow',
                        'INFO': 'blue'
                    }.get(issue.severity.value, 'white')
                    console.print(
                        f"[{severity_color}]{issue.severity.value}[/{severity_color}] "
                        f"[dim]{rel_path}:{issue.line}[/dim] {issue.message}"
                    )

            if file_issues:
                files_with_issues += 1
                if not verbose:
                    # Summary per file
                    rel_path = file_path.relative_to(repo_path)
                    console.print(f"✗ [cyan]{rel_path}[/cyan] - {len(file_issues)} issue(s)")

        # Print summary
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Files checked: {len(files_to_check)}")
        console.print(f"  Files with issues: {files_with_issues}")
        console.print(f"  Total issues: {total_issues}")

        if total_issues > 0:
            console.print(f"\n[yellow]Run 'cmr docs fix' to fix issues automatically[/yellow]")
            raise typer.Exit(1)
        else:
            console.print(f"\n[green]✅ All checks passed[/green]")

    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        import traceback
        traceback.print_exc()
        raise typer.Exit(1)


@docs.command()
def fix(
    path: str = typer.Argument(
        ".",
        help="Path to repository or file to fix"
    ),
    rules: Optional[List[str]] = typer.Option(
        None,
        "--rule",
        "-r",
        help="Specific rules to run (can be used multiple times)"
    ),
    category: Optional[List[str]] = typer.Option(
        None,
        "--category",
        "-c",
        help="Rule categories to run: headers, links, lists, code, toc, formatting, all"
    ),
    pattern: Optional[List[str]] = typer.Option(
        None,
        "--pattern",
        help="Glob pattern for files to fix (can be used multiple times)"
    ),
    ignore: Optional[List[str]] = typer.Option(
        None,
        "--ignore",
        help="Glob pattern for files to ignore (can be used multiple times)"
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be fixed without making changes"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed output"
    ),
) -> None:
    """Apply automatic fixes to documentation (single-pass).

    Uses the new DocumentProcessor for efficient fixing:
    - Single file read + write per document
    - Batch operations for mdformat and pymarkdownlnt
    - Streaming progress output

    Examples:
        cmr docs fix                              # Fix all issues
        cmr docs fix --rule toc-generation        # Only update TOCs
        cmr docs fix --category formatting        # Only formatting fixes
        cmr docs fix --dry-run                    # Preview changes
        cmr docs fix README.md                    # Fix single file

    Auto-fixable rules:
        header-emoji-prefix     - Add emoji prefixes to headers
        link-format             - Add emoji prefixes to links
        ordered-list-numbering  - Fix list numbering (1, 2, 3)
        code-block-language     - Add language to code blocks
        toc-generation          - Generate/update Table of Contents
        mdformat                - Standard markdown formatting
        pymarkdownlnt           - Fix 18+ markdown lint issues

    Not auto-fixable:
        header-hierarchy        - Header level skips (requires manual fix)
    """
    try:
        resolved_path = Path(path).resolve()

        if not resolved_path.exists():
            console.print(f"[bold red]Error:[/bold red] Path not found: {path}")
            raise typer.Exit(1)

        # Determine repository root
        is_single_file = resolved_path.is_file()
        repo_path = resolved_path.parent if is_single_file else resolved_path

        # Load template config
        config = TemplateConfig(repo_path)

        # Create rules based on selection
        if rules:
            from cmrlab.core.rule_factory import create_rules_by_name
            rule_set = set(rules)
            selected_rules = create_rules_by_name(config, rule_set)
            rule_desc = f"{len(selected_rules)} selected rule(s)"
        elif category:
            categories = set(cat.strip() for cat in category)
            selected_rules = create_rules_by_category(config, categories)
            rule_desc = f"category: {', '.join(sorted(categories))}"
        else:
            selected_rules = create_all_rules(config)
            rule_desc = "all rules"

        # Print header
        mode_label = "[bold yellow]DRY-RUN[/bold yellow]" if dry_run else "[green]APPLY[/green]"
        console.print(f"\n🔧 [bold]Documentation Fix[/bold] - {mode_label}")
        console.print(f"   Path: {_relpath(resolved_path)}")
        console.print(f"   Rules: {rule_desc} ({len(selected_rules)} enabled)")

        # Create processor
        processor = DocumentProcessor(selected_rules)

        # Get files to process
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

        if not files_to_fix:
            console.print("[yellow]No markdown files found[/yellow]")
            return

        console.print(f"   Files: {len(files_to_fix)} markdown file(s)\n")

        # Process files
        mode = 'validate' if dry_run else 'fix'
        total_issues = 0
        total_fixed = 0
        files_with_fixes = 0

        for file_path in files_to_fix:
            file_issues = []
            file_fixes = 0

            # Process file
            for issue, was_fixed in processor.process_file(file_path, mode=mode):
                file_issues.append((issue, was_fixed))
                total_issues += 1
                if was_fixed:
                    file_fixes += 1
                    total_fixed += 1

                # Print immediately (streaming)
                if verbose or (was_fixed and not dry_run):
                    rel_path = file_path.relative_to(repo_path)
                    status = "✓ FIXED" if was_fixed else "✗ FOUND"
                    color = "green" if was_fixed else "yellow"
                    console.print(
                        f"[{color}]{status}[/{color}] "
                        f"[dim]{rel_path}:{issue.line}[/dim] {issue.message}"
                    )

            if file_fixes > 0:
                files_with_fixes += 1
                if not verbose and not dry_run:
                    rel_path = file_path.relative_to(repo_path)
                    console.print(f"✓ [cyan]{rel_path}[/cyan] - {file_fixes} fix(es) applied")
            elif file_issues and not verbose and dry_run:
                rel_path = file_path.relative_to(repo_path)
                console.print(f"✗ [cyan]{rel_path}[/cyan] - {len(file_issues)} issue(s) found")

        # Print summary
        console.print(f"\n[bold]Summary:[/bold]")
        console.print(f"  Files processed: {len(files_to_fix)}")
        console.print(f"  Files with fixes: {files_with_fixes}")
        console.print(f"  Issues found: {total_issues}")
        console.print(f"  Fixes applied: {total_fixed}")

        if dry_run and total_issues > 0:
            console.print(f"\n[yellow]Run without --dry-run to apply fixes[/yellow]")
        elif total_fixed > 0:
            console.print(f"\n[green]✅ {total_fixed} fix(es) applied successfully[/green]")
        elif total_issues == 0:
            console.print(f"\n[green]✅ No issues found[/green]")
        else:
            console.print(f"\n[yellow]⚠️  {total_issues} issue(s) cannot be auto-fixed[/yellow]")

    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        import traceback
        traceback.print_exc()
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
                header.shortcode,  # With : to be rendered (e.g., ":telescope:")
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
