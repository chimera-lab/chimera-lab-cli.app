"""Repository service for managing chimera-lab repository operations.

Encapsulates business logic for repository initialization, template detection,
validation, and structure management. Delegates git operations to GitClient.
"""

import re
from pathlib import Path
from typing import Optional, List, Set, Dict, Any
from rich.console import Console

from cmrlab.services.git_client import GitClient
from cmrlab.core.walker import Walker
from cmrlab.core.file_filter import get_markdown_files as get_repo_markdown_files
from cmrlab.types.service_models import (
    TemplateDetectionResult,
    MarkdownStructureReport,
    FileHeaderReport,
    RepoInitResult,
)
from cmrlab.utils.console import (
    load_repo_metadata,
    get_chimera_lab_dir,
    ensure_chimera_lab_dir,
)

console = Console()


class RepositoryService:
    """Service for repository-level operations.
    
    Handles template detection, initialization, validation, and file operations.
    Designed to be testable with dependency injection of GitClient.
    """
    
    def __init__(self, git_client: Optional[GitClient] = None):
        """Initialize RepositoryService.
        
        Args:
            git_client: GitClient instance (creates default if None)
        """
        self.git_client = git_client or GitClient()
    
    # ========================================================================
    # Template Detection
    # ========================================================================
    
    def detect_template_from_suffix(self, repo_name: str) -> Optional[str]:
        """Detect template from repository name suffix.
        
        Uses common suffix to template mappings:
        - .topic -> topic.template
        - .project -> project.template
        - etc.
        
        Args:
            repo_name: Repository name
            
        Returns:
            Template name or None
        """
        suffix_map = {
            ".topic": "topic.template",
            ".project": "project.template",
            ".app": "app.template",
            ".package": "package.template",
            ".scaffold": "scaffold.template",
            ".overview": "overview.template",
            ".diy": "diy.template",
        }
        
        for suffix, template in suffix_map.items():
            if repo_name.endswith(suffix):
                return template
        return None
    
    def detect_template_from_git(self, repo_path: Path) -> TemplateDetectionResult:
        """Detect template from GitHub repository metadata.
        
        Tries multiple methods:
        1. GitHub API via 'gh repo view' (gets templateRepository.name)
        2. Git config 'template.name'
        
        Args:
            repo_path: Path to repository
            
        Returns:
            TemplateDetectionResult with detected template and method
        """
        # Try GitHub CLI first
        template_name = self.git_client.get_template_repository_name(repo_path)
        if template_name:
            console.print(f"[dim]Detected template from GitHub:[/dim] {template_name}")
            return TemplateDetectionResult(
                template_name=template_name,
                detection_method="github_api",
                confidence="high"
            )
        
        # Try git config
        template_name = self.git_client.get_config("template.name", repo_path)
        if template_name:
            console.print(f"[dim]Detected template from git config:[/dim] {template_name}")
            return TemplateDetectionResult(
                template_name=template_name,
                detection_method="git_config",
                confidence="medium"
            )
        
        # No detection
        return TemplateDetectionResult(
            template_name=None,
            detection_method=None,
            confidence="unknown"
        )
    
    def detect_template(self, repo_path: Path) -> TemplateDetectionResult:
        """Detect template using all available methods.
        
        Priority order:
        1. Existing .chimera-lab/.template reference
        2. GitHub/git metadata
        3. Repository metadata (meta.json)
        4. Name suffix detection
        
        Args:
            repo_path: Path to repository
            
        Returns:
            TemplateDetectionResult with best detection available
        """
        repo_name = repo_path.name
        
        # 1. Check existing template reference
        template = self.load_template_reference(repo_path)
        if template:
            return TemplateDetectionResult(
                template_name=template,
                detection_method="existing_reference",
                confidence="high"
            )
        
        # 2. Try git/GitHub detection
        result = self.detect_template_from_git(repo_path)
        if result.detected:
            return result
        
        # 3. Try metadata
        try:
            meta = load_repo_metadata(repo_path)
            template = meta.get("template")
            if template:
                return TemplateDetectionResult(
                    template_name=template,
                    detection_method="metadata",
                    confidence="medium"
                )
        except Exception:
            pass
        
        # 4. Try suffix detection
        template = self.detect_template_from_suffix(repo_name)
        if template:
            return TemplateDetectionResult(
                template_name=template,
                detection_method="suffix",
                confidence="low"
            )
        
        # No detection
        return TemplateDetectionResult(
            template_name=None,
            detection_method=None,
            confidence="unknown"
        )
    
    def load_template_reference(self, repo_path: Path) -> Optional[str]:
        """Load template reference from .chimera-lab/.template.
        
        Checks for:
        1. Git submodule directory
        2. Text file with template name
        
        Args:
            repo_path: Path to repository
            
        Returns:
            Template name or None
        """
        chimera_lab_dir = get_chimera_lab_dir(repo_path)
        if not chimera_lab_dir:
            return None
        
        template_path = chimera_lab_dir / ".template"
        
        # Check if it's a submodule directory
        if template_path.exists() and template_path.is_dir():
            # Try to extract from submodule URL
            result = self.git_client.run_git_command(
                ["config", "-f", ".gitmodules", "--get", "submodule..chimera-lab/.template.url"],
                cwd=repo_path,
                timeout=5
            )
            
            if result.success:
                url = result.stdout.strip()
                # Extract template name from URL path
                template_name = Path(url).name
                # Remove .git extension if present
                if template_name.endswith('.git'):
                    template_name = template_name[:-4]
                if template_name:
                    console.print(f"[dim]Loaded template from submodule:[/dim] {template_name}")
                    return template_name
            return None
        
        # Check if it's a text file
        if template_path.exists() and template_path.is_file():
            return template_path.read_text().strip()
        
        return None
    
    def save_template_reference(
        self,
        repo_path: Path,
        template_name: str,
        template_path: Optional[Path] = None
    ) -> bool:
        """Save template reference to .chimera-lab/.template.
        
        Tries to add as submodule if template exists, otherwise saves as text file.
        
        Args:
            repo_path: Path to repository
            template_name: Name of template
            template_path: Path to template directory (for submodule)
            
        Returns:
            True if saved successfully
        """
        chimera_lab_dir = ensure_chimera_lab_dir(repo_path)
        
        # Try to add as submodule if template exists
        if template_path and template_path.exists() and self.git_client.is_git_repository(repo_path):
            # Get remote URL if possible
            remote_url = self.git_client.get_remote_url(template_path)
            if remote_url:
                result = self.git_client.add_submodule(
                    repo_path,
                    remote_url,
                    ".chimera-lab/.template"
                )
                if result.success:
                    console.print("[dim]Template added as submodule[/dim]")
                    return True
        
        # Fallback: save as text file
        template_file = chimera_lab_dir / ".template"
        
        # Don't overwrite if it's a directory (submodule)
        if template_file.exists() and template_file.is_dir():
            console.print("[dim]Template submodule exists, skipping file creation[/dim]")
            return True
        
        template_file.write_text(template_name)
        console.print(f"[dim]Saved template reference:[/dim] .chimera-lab/.template")
        return True
    
    # ========================================================================
    # Markdown Operations
    # ========================================================================
    
    def get_markdown_files(self, directory: Path) -> Set[Path]:
        """Get all .md files in directory as relative paths.
        
        Uses the file_filter module which respects .gitignore and excludes
        files outside the repository and in ignored directories.
        
        Args:
            directory: Root directory to scan
            
        Returns:
            Set of Path objects (relative to directory) for all markdown files
        """
        # Use the file_filter module which respects .gitignore
        absolute_files = get_repo_markdown_files(directory)
        # Convert to relative paths to maintain compatibility
        return {f.relative_to(directory) for f in absolute_files}
    
    def extract_headers(self, file_path: Path) -> List[str]:
        """Extract all markdown headers from a file.
        
        Args:
            file_path: Path to markdown file
            
        Returns:
            List of header text (without # markers)
        """
        if not file_path.exists():
            return []
        
        content = file_path.read_text()
        headers = re.findall(r'^#{1,6}\s+(.+)$', content, re.MULTILINE)
        return headers
    
    # ========================================================================
    # Validation
    # ========================================================================
    
    def validate_markdown_structure(
        self,
        repo_path: Path,
        template_dir: Path
    ) -> MarkdownStructureReport:
        """Validate that repository has required .md files from template.
        
        Args:
            repo_path: Path to repository
            template_dir: Path to template directory
            
        Returns:
            MarkdownStructureReport with validation results
        """
        template_md = self.get_markdown_files(template_dir)
        repo_md = self.get_markdown_files(repo_path)
        
        # Exclude .chimera-lab directory
        repo_md = {f for f in repo_md if not str(f).startswith(".chimera-lab")}
        
        missing = sorted(template_md - repo_md)
        extra = sorted(repo_md - template_md)
        matching = sorted(template_md & repo_md)
        
        return MarkdownStructureReport(
            missing=missing,
            extra=extra,
            matching=matching,
            template_count=len(template_md),
            repo_count=len(repo_md)
        )
    
    def validate_file_headers(
        self,
        repo_path: Path,
        template_dir: Path,
        file_rel_path: Path
    ) -> FileHeaderReport:
        """Validate that a file has expected headers from template.
        
        Args:
            repo_path: Path to repository
            template_dir: Path to template directory
            file_rel_path: Relative path to file being validated
            
        Returns:
            FileHeaderReport with validation results
        """
        template_file = template_dir / file_rel_path
        repo_file = repo_path / file_rel_path
        
        template_headers = self.extract_headers(template_file) if template_file.exists() else []
        repo_headers = self.extract_headers(repo_file) if repo_file.exists() else []
        
        missing = [h for h in template_headers if h not in repo_headers]
        
        return FileHeaderReport(
            file_path=file_rel_path,
            template_headers=template_headers,
            repo_headers=repo_headers,
            missing_headers=missing
        )
    
    # ========================================================================
    # Available Templates
    # ========================================================================
    
    def get_available_templates(self) -> List[str]:
        """Get list of available templates from organization repositories.
        
        Uses Walker to find all repositories that are templates.
        
        Returns:
            List of template names
        """
        try:
            repos = Walker.get_repos()
            templates = [
                repo.name 
                for repo in repos 
                if repo.name.endswith(".template") or repo.is_template
            ]
            
            # Fallback to template.topic directory scan if no templates found
            if not templates:
                org_path = Walker.get_org_path()
                if org_path:
                    template_dir = Path(org_path) / "template.topic"
                    if template_dir.exists():
                        templates = [
                            item.name 
                            for item in template_dir.iterdir() 
                            if item.is_dir() and item.name.endswith(".template")
                        ]
            
            return sorted(templates) if templates else []
        except Exception:
            # Fallback to hardcoded list if Walker fails
            return [
                "app.template",
                "diy.template",
                "overview.template",
                "package.template",
                "project.template",
                "scaffold.template",
                "topic.template",
            ]
