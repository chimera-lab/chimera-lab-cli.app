"""Agent skills management commands.

Commands for managing Agent Skills (open standard):
- cmr docs skills list - List available and installed skills
- cmr docs skills show - Show skill details
- cmr docs skills create - Create new skill directory structure
- cmr docs skills validate - Validate skill structure
- cmr docs skills install - Install skill from org defaults

Skills are stored in:
- Organization defaults: {org_root}/.chimera-lab/skills/<skill-name>/
- Repository: {repo}/.github/skills/<skill-name>/

Each skill is a directory containing:
- SKILL.md (required): Markdown file with YAML frontmatter
- Scripts, examples, templates (optional): Additional resources

More information: https://github.com/agentskills/agentskills
"""

import shutil
from pathlib import Path
from typing import Dict, List, Optional

import typer
from rich.syntax import Syntax
from rich.table import Table

from cmrlab.core.path_resolver import PathResolver
from cmrlab.types.skills import SkillCollection, SkillDocument, SkillFrontmatter, SkillStatus
from cmrlab.utils.console import console

app = typer.Typer(help="Manage Agent Skills")


# ============================================================================
# Helper Functions
# ============================================================================


def get_org_skills() -> SkillCollection:
    """Get organization-level skills collection."""
    org_skills_dir = PathResolver.get_org_skills_dir()
    if not org_skills_dir:
        return SkillCollection(skills={}, source_dir=Path())
    return SkillCollection.from_directory(org_skills_dir)


def get_repo_skills() -> SkillCollection:
    """Get repository-level skills collection."""
    repo_skills_dir = PathResolver.get_repo_skills_dir()
    if not repo_skills_dir:
        return SkillCollection(skills={}, source_dir=Path())
    return SkillCollection.from_directory(repo_skills_dir)


def determine_skill_status(
    skill_name: str,
    org_skills: SkillCollection,
    repo_skills: SkillCollection
) -> SkillStatus:
    """Determine installation status of a skill.
    
    Args:
        skill_name: Name of skill to check
        org_skills: Organization skills collection
        repo_skills: Repository skills collection
        
    Returns:
        SkillStatus enum value
    """
    in_org = skill_name in org_skills.skills
    in_repo = skill_name in repo_skills.skills
    
    if in_repo and not in_org:
        return SkillStatus.LOCAL
    elif in_repo and in_org:
        # Could check for modifications here
        return SkillStatus.INSTALLED
    elif not in_repo and in_org:
        return SkillStatus.AVAILABLE
    else:
        return SkillStatus.LOCAL


# ============================================================================
# Commands
# ============================================================================


@app.command()
def list(
    org_only: bool = typer.Option(False, "--org-only", help="Show only org skills"),
    repo_only: bool = typer.Option(False, "--repo-only", help="Show only repo skills"),
    show_resources: bool = typer.Option(False, "--resources", help="Show resource count"),
):
    """List available and installed skills.
    
    Shows skills from both organization defaults and repository overrides.
    Use --org-only or --repo-only to filter by location.
    
    Examples:
        cmr docs skills list
        cmr docs skills list --org-only
        cmr docs skills list --resources
    """
    org_skills = get_org_skills() if not repo_only else SkillCollection(skills={}, source_dir=Path())
    repo_skills = get_repo_skills() if not org_only else SkillCollection(skills={}, source_dir=Path())
    
    # Combine skill names
    all_skill_names = set(org_skills.list_skills()) | set(repo_skills.list_skills())
    
    if not all_skill_names:
        console.print("[yellow]No skills found[/yellow]")
        return
    
    table = Table(title="Agent Skills")
    table.add_column("Name", style="cyan")
    table.add_column("Status", style="magenta")
    table.add_column("Location", style="blue")
    if show_resources:
        table.add_column("Resources", style="green")
    
    for skill_name in sorted(all_skill_names):
        status = determine_skill_status(skill_name, org_skills, repo_skills)
        
        # Determine location
        locations = []
        if skill_name in org_skills.skills:
            locations.append("org")
        if skill_name in repo_skills.skills:
            locations.append("repo")
        location_str = ", ".join(locations)
        
        # Get resource count if requested
        if show_resources:
            skill = repo_skills.get_skill(skill_name) or org_skills.get_skill(skill_name)
            resource_count = len(skill.resources) if skill else 0
            table.add_row(skill_name, status.value, location_str, str(resource_count))
        else:
            table.add_row(skill_name, status.value, location_str)
    
    console.print(table)
    console.print(f"\n[bold]Total:[/bold] {len(all_skill_names)} skills")


@app.command()
def show(
    skill_name: str = typer.Argument(..., help="Skill name to display"),
    resources: bool = typer.Option(False, "--resources", help="Show bundled resources"),
    instructions: bool = typer.Option(False, "--instructions", help="Show full instructions"),
):
    """Show skill details and metadata.
    
    Displays skill frontmatter, description, and optionally the full
    instructions and bundled resources.
    
    Examples:
        cmr docs skills show doc-generator
        cmr docs skills show doc-generator --resources
        cmr docs skills show github-actions-debug --instructions
    """
    org_skills = get_org_skills()
    repo_skills = get_repo_skills()
    
    # Try repo first, fallback to org
    skill = repo_skills.get_skill(skill_name) or org_skills.get_skill(skill_name)
    
    if not skill:
        console.print(f"[bold red]Error:[/bold red] Skill '{skill_name}' not found")
        raise typer.Exit(1)
    
    # Display frontmatter
    console.print(f"\n[bold cyan]Skill:[/bold cyan] {skill.frontmatter.name}")
    console.print(f"[bold]Description:[/bold] {skill.frontmatter.description}")
    
    if skill.frontmatter.version:
        console.print(f"[bold]Version:[/bold] {skill.frontmatter.version}")
    
    if skill.frontmatter.license:
        console.print(f"[bold]License:[/bold] {skill.frontmatter.license}")
    
    if skill.frontmatter.tags:
        console.print(f"[bold]Tags:[/bold] {', '.join(skill.frontmatter.tags)}")
    
    if skill.frontmatter.dependencies:
        console.print(f"[bold]Dependencies:[/bold] {', '.join(skill.frontmatter.dependencies)}")
    
    console.print(f"[bold]Location:[/bold] {skill.skill_dir}")
    console.print(f"[bold]Status:[/bold] {skill.status.value}")
    
    # Show resources if requested
    if resources and skill.has_resources():
        console.print(f"\n[bold]Resources ({len(skill.resources)}):[/bold]")
        for resource in sorted(skill.resources):
            rel_path = resource.relative_to(skill.skill_dir)
            console.print(f"  - {rel_path}")
    
    # Show instructions if requested
    if instructions:
        console.print("\n[bold]Instructions:[/bold]")
        syntax = Syntax(skill.instructions, "markdown", theme="monokai")
        console.print(syntax)


@app.command()
def create(
    skill_name: str = typer.Argument(..., help="Skill name (kebab-case)"),
    description: str = typer.Option(..., "--desc", help="Skill description"),
    with_scripts: bool = typer.Option(False, "--scripts", help="Create scripts/ subdirectory"),
    with_examples: bool = typer.Option(False, "--examples", help="Create examples/ subdirectory"),
    license: Optional[str] = typer.Option(None, "--license", help="License (e.g., MIT)"),
):
    """Create new skill directory structure with SKILL.md template.
    
    Creates a skill directory in the repository with:
    - SKILL.md with frontmatter template
    - Optional scripts/ subdirectory
    - Optional examples/ subdirectory
    
    Examples:
        cmr docs skills create my-skill --desc "Description here"
        cmr docs skills create api-testing --desc "API test helpers" --scripts --examples
        cmr docs skills create doc-gen --desc "Doc generator" --license MIT
    """
    # Validate skill name format
    if not skill_name.islower() or " " in skill_name:
        console.print("[bold red]Error:[/bold red] Skill name must be lowercase with hyphens")
        raise typer.Exit(1)
    
    # Get repo skills directory
    repo_skills_dir = PathResolver.get_repo_skills_dir(create=True)
    if not repo_skills_dir:
        console.print("[bold red]Error:[/bold red] Not in a repository")
        raise typer.Exit(1)
    
    # Create skill directory
    skill_dir = repo_skills_dir / skill_name
    if skill_dir.exists():
        console.print(f"[bold red]Error:[/bold red] Skill directory already exists: {skill_dir}")
        raise typer.Exit(1)
    
    skill_dir.mkdir(parents=True)
    
    # Create SKILL.md with template
    skill_file = skill_dir / "SKILL.md"
    frontmatter_lines = [
        "---",
        f"name: {skill_name}",
        f"description: {description}",
    ]
    
    if license:
        frontmatter_lines.append(f"license: {license}")
    
    frontmatter_lines.append("---")
    
    skill_content = "\n".join(frontmatter_lines) + "\n\n"
    skill_content += "## Instructions\n\n"
    skill_content += "Add detailed instructions for Copilot here.\n\n"
    skill_content += "When asked to perform [specific task], follow these steps:\n\n"
    skill_content += "1. Step one description\n"
    skill_content += "2. Step two description\n"
    skill_content += "3. Step three description\n"
    
    skill_file.write_text(skill_content)
    
    # Create optional subdirectories
    if with_scripts:
        scripts_dir = skill_dir / "scripts"
        scripts_dir.mkdir()
        console.print(f"Created: {scripts_dir.relative_to(PathResolver.get_repo_path() or Path.cwd())}")
    
    if with_examples:
        examples_dir = skill_dir / "examples"
        examples_dir.mkdir()
        console.print(f"Created: {examples_dir.relative_to(PathResolver.get_repo_path() or Path.cwd())}")
    
    console.print(f"[bold green]Success:[/bold green] Created skill: {skill_name}")
    console.print(f"Location: {skill_file.relative_to(PathResolver.get_repo_path() or Path.cwd())}")
    console.print("\nEdit SKILL.md to add instructions and customize metadata.")


@app.command()
def validate(
    skill_name: Optional[str] = typer.Argument(None, help="Validate specific skill"),
):
    """Validate skill structure and SKILL.md frontmatter.
    
    Checks:
    - SKILL.md file exists
    - Valid frontmatter (name, description required)
    - Name matches directory name
    - Name format (lowercase with hyphens)
    
    Examples:
        cmr docs skills validate              # Validate all skills
        cmr docs skills validate doc-generator  # Validate specific skill
    """
    repo_skills = get_repo_skills()
    
    if skill_name:
        # Validate specific skill
        skill = repo_skills.get_skill(skill_name)
        if not skill:
            console.print(f"[bold red]Error:[/bold red] Skill '{skill_name}' not found")
            raise typer.Exit(1)
        
        issues = _validate_skill(skill)
        if issues:
            console.print(f"\n[bold red]Issues found in {skill_name}:[/bold red]")
            for issue in issues:
                console.print(f"  - {issue}")
            raise typer.Exit(1)
        else:
            console.print(f"[bold green]Success:[/bold green] Skill '{skill_name}' is valid")
    else:
        # Validate all skills
        if not repo_skills.count():
            console.print("[yellow]No skills found to validate[/yellow]")
            return
        
        total_issues = 0
        for skill_name, skill in repo_skills.skills.items():
            issues = _validate_skill(skill)
            if issues:
                console.print(f"\n[bold red]{skill_name}:[/bold red]")
                for issue in issues:
                    console.print(f"  - {issue}")
                total_issues += len(issues)
        
        if total_issues == 0:
            console.print(f"[bold green]Success:[/bold green] All {repo_skills.count()} skills are valid")
        else:
            console.print(f"\n[bold red]Found {total_issues} issues in skills[/bold red]")
            raise typer.Exit(1)


def _validate_skill(skill: SkillDocument) -> List[str]:
    """Validate a single skill and return list of issues."""
    issues = []
    
    # Check SKILL.md exists
    if not skill.skill_file.exists():
        issues.append("Missing SKILL.md file")
    
    # Check name format
    if not skill.frontmatter.name.islower() or " " in skill.frontmatter.name:
        issues.append("Skill name must be lowercase with hyphens")
    
    # Check name matches directory
    if skill.frontmatter.name != skill.skill_dir.name:
        issues.append(f"Name mismatch: frontmatter='{skill.frontmatter.name}' dir='{skill.skill_dir.name}'")
    
    # Check required fields
    if not skill.frontmatter.description:
        issues.append("Missing description in frontmatter")
    
    # Check instructions not empty
    if not skill.instructions.strip():
        issues.append("Empty instructions body")
    
    return issues


@app.command()
def install(
    skill_name: str = typer.Argument(..., help="Skill to install from org defaults"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing skill"),
):
    """Install skill from org defaults to repository.
    
    Copies the entire skill directory (SKILL.md + resources) from
    organization defaults to the repository.
    
    Examples:
        cmr docs skills install doc-generator
        cmr docs skills install api-testing --force
    """
    org_skills = get_org_skills()
    repo_skills = get_repo_skills()
    
    # Check skill exists in org
    org_skill = org_skills.get_skill(skill_name)
    if not org_skill:
        console.print(f"[bold red]Error:[/bold red] Skill '{skill_name}' not found in org defaults")
        raise typer.Exit(1)
    
    # Check if already installed
    if skill_name in repo_skills.skills and not force:
        console.print(f"[bold yellow]Warning:[/bold yellow] Skill '{skill_name}' already installed")
        console.print("Use --force to overwrite")
        raise typer.Exit(1)
    
    # Get repo skills directory
    repo_skills_dir = PathResolver.get_repo_skills_dir(create=True)
    if not repo_skills_dir:
        console.print("[bold red]Error:[/bold red] Not in a repository")
        raise typer.Exit(1)
    
    # Copy skill directory
    dest_dir = repo_skills_dir / skill_name
    if dest_dir.exists() and force:
        shutil.rmtree(dest_dir)
    
    shutil.copytree(org_skill.skill_dir, dest_dir)
    
    console.print(f"[bold green]Success:[/bold green] Installed skill: {skill_name}")
    console.print(f"Location: {dest_dir.relative_to(PathResolver.get_repo_path() or Path.cwd())}")
    
    # Show resources if any
    if org_skill.has_resources():
        console.print(f"Resources: {len(org_skill.resources)} files copied")
