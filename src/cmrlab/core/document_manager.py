"""Generic document manager for agents, prompts, and knowledge documents.

This module provides a generic DocumentManager[T] class that encapsulates
common operations for managing documents that follow the chimera-lab pattern:
- Org defaults: {org_root}/.chimera-lab/{doc_type}/
- Repository: {repo}/.github/{doc_type}/

DocumentManager handles:
- Discovery (finding documents in org/repo)
- Status determination (available, installed, outdated, customized, local)
- Installation (copying from org to repo)
- Update detection (version and content comparison)
"""

from pathlib import Path
from typing import Dict, Generic, Optional, Protocol, TypeVar

from cmrlab.core.path_resolver import PathResolver
from cmrlab.types.agents import DocumentStatus, Frontmatter
from cmrlab.utils.console import console
from cmrlab.utils.frontmatter import FrontmatterError


# ============================================================================
# Document Protocol
# ============================================================================


class DocumentProtocol(Protocol):
    """Protocol that document types must implement."""
    
    frontmatter: Frontmatter
    content: str
    file_path: Path
    status: DocumentStatus


T = TypeVar('T', bound=DocumentProtocol)


# ============================================================================
# Generic Document Manager
# ============================================================================


class DocumentManager(Generic[T]):
    """Generic manager for chimera-lab documents.
    
    Type Parameters:
        T: Document type (AgentDocument, PromptDocument, KnowledgeDocument)
    
    Attributes:
        doc_type: Document type name (agents, prompts, knowledge)
        org_subdir: Organization subdirectory name
        repo_subdir: Repository subdirectory name
        file_extension: File extension (default: .md)
        loader: Function to load document from file path
        patterns_func: Function to get file patterns for discovery
    """
    
    def __init__(
        self,
        doc_type: str,
        org_subdir: str,
        repo_subdir: str,
        loader: callable,
        patterns_func: Optional[callable] = None,
        file_extension: str = ".md"
    ):
        """Initialize document manager.
        
        Args:
            doc_type: Document type name for display
            org_subdir: Organization subdirectory (e.g., ".chimera-lab/agents")
            repo_subdir: Repository subdirectory (e.g., ".github/agents")
            loader: Function to load document from Path
            patterns_func: Function to get file patterns (repo_path) -> List[str]
            file_extension: File extension (default: .md)
        """
        self.doc_type = doc_type
        self.org_subdir = org_subdir
        self.repo_subdir = repo_subdir
        self.loader = loader
        self.patterns_func = patterns_func
        self.file_extension = file_extension
    
    # ========================================================================
    # Directory Discovery
    # ========================================================================
    
    def get_org_dir(self) -> Optional[Path]:
        """Get organization documents directory.
        
        Returns:
            Path to org directory or None if not found
        """
        org_root = PathResolver.find_org_root()
        if not org_root:
            return None
        
        doc_dir = org_root / self.org_subdir
        return doc_dir if doc_dir.exists() else None
    
    def get_repo_dir(self, create: bool = False) -> Optional[Path]:
        """Get repository documents directory.
        
        Args:
            create: Create directory if it doesn't exist
        
        Returns:
            Path to repo directory or None if not found
        """
        repo_root = PathResolver.find_repo_root()
        if not repo_root:
            return None
        
        doc_dir = repo_root / self.repo_subdir
        
        if create and not doc_dir.exists():
            doc_dir.mkdir(parents=True, exist_ok=True)
        
        return doc_dir if doc_dir.exists() or create else None
    
    # ========================================================================
    # Document Discovery
    # ========================================================================
    
    def discover_documents(self, directory: Optional[Path], repo_path: Optional[Path] = None) -> Dict[str, T]:
        """Discover documents in a directory using configurable patterns.
        
        Args:
            directory: Directory to search for documents (can be None if using repo-relative patterns)
            repo_path: Repository path for loading patterns (uses directory parent if None)
        
        Returns:
            Dict mapping document name to document instance
        """
        documents: Dict[str, T] = {}
        
        # If patterns_func provided, use configurable patterns
        if self.patterns_func:
            # Determine repository path for pattern loading
            if repo_path is None:
                if directory and directory.parent:
                    repo_path = directory.parent
                else:
                    repo_path = Path.cwd()
            
            # For pattern-based discovery, we don't need directory to exist
            # since patterns may point to locations relative to repo root
            
            patterns = self.patterns_func(repo_path)
            
            for pattern in patterns:
                # Determine if pattern is repo-relative or directory-relative
                # Patterns starting with a directory path (not *, **, or .) are repo-relative
                # Examples:
                #   - ".github/agents/*.md" → repo-relative (starts with dot)
                #   - "docs/knowledge/*.md" → repo-relative (starts with directory name)
                #   - "**/*.md" → directory-relative (glob pattern)
                #   - "*.md" → directory-relative (glob pattern)
                is_repo_relative = not pattern.startswith('*') and not pattern.startswith('**/')
                
                if is_repo_relative:
                    # Pattern is relative to repo root
                    base_path = repo_path
                else:
                    # Pattern is a glob relative to directory
                    # If directory is None, skip this pattern
                    if not directory:
                        continue
                    base_path = directory
                
                for file_path in base_path.glob(pattern):
                    if not file_path.is_file():
                        continue
                    try:
                        doc = self.loader(file_path)
                        if doc:
                            documents[doc.frontmatter.name] = doc
                    except (FrontmatterError, Exception):
                        # Skip invalid files
                        continue
        else:
            # Simple pattern matching by extension (original behavior)
            # Requires directory to exist
            if not directory or not directory.exists():
                return documents
            
            for file_path in directory.glob(f"*{self.file_extension}"):
                try:
                    doc = self.loader(file_path)
                    if doc:
                        # Use frontmatter name as key (more reliable than filename)
                        # This ensures consistent naming regardless of file naming conventions
                        name = doc.frontmatter.name
                        documents[name] = doc
                except (FrontmatterError, Exception):
                    # Skip invalid files
                    continue
        
        return documents
    
    # ========================================================================
    # Status Determination
    # ========================================================================
    
    def compare_documents(self, org_doc: T, repo_doc: T) -> DocumentStatus:
        """Compare org and repo documents to determine status.
        
        Args:
            org_doc: Document from organization defaults
            repo_doc: Document from repository
        
        Returns:
            DocumentStatus (INSTALLED, OUTDATED, CUSTOMIZED)
        """
        # Check version first
        if org_doc.frontmatter.is_newer_than(repo_doc.frontmatter.version):
            return DocumentStatus.OUTDATED
        
        # Check if content differs (customized)
        if org_doc.content != repo_doc.content:
            return DocumentStatus.CUSTOMIZED
        
        # Same version and content
        return DocumentStatus.INSTALLED
    
    def get_document_status(
        self,
        name: str,
        org_docs: Dict[str, T],
        repo_docs: Dict[str, T]
    ) -> DocumentStatus:
        """Determine status of a document.
        
        Args:
            name: Document name
            org_docs: Documents from org defaults
            repo_docs: Documents from repo
        
        Returns:
            DocumentStatus for the document
        """
        in_org = name in org_docs
        in_repo = name in repo_docs
        
        if not in_repo and in_org:
            return DocumentStatus.AVAILABLE
        
        if in_repo and not in_org:
            return DocumentStatus.LOCAL
        
        if in_repo and in_org:
            return self.compare_documents(org_docs[name], repo_docs[name])
        
        # Should not reach here
        return DocumentStatus.AVAILABLE
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    def format_status(self, status: DocumentStatus) -> str:
        """Format document status with emoji."""
        return {
            DocumentStatus.AVAILABLE: ":package: Available",
            DocumentStatus.INSTALLED: ":check_mark: Installed",
            DocumentStatus.OUTDATED: ":warning: Outdated",
            DocumentStatus.CUSTOMIZED: ":pencil: Customized",
            DocumentStatus.LOCAL: ":house: Local",
        }.get(status, status.value)
    
    def print_not_found_message(self) -> None:
        """Print message when no document directories found."""
        console.print(f"[yellow]No {self.doc_type} directories found[/yellow]")
        console.print("\nLooking for:")
        console.print(f"  - {{org_root}}/{self.org_subdir}/")
        console.print(f"  - {{repo}}/{self.repo_subdir}/")
    
    def ensure_both_dirs_exist(self) -> tuple[Optional[Path], Optional[Path]]:
        """Get both org and repo directories, warn if none exist.
        
        Returns:
            Tuple of (org_dir, repo_dir), either may be None
        
        Raises:
            typer.Exit: If neither directory exists
        """
        import typer
        
        org_dir = self.get_org_dir()
        repo_dir = self.get_repo_dir(create=False)
        
        if not org_dir and not repo_dir:
            self.print_not_found_message()
            raise typer.Exit(1)
        
        return org_dir, repo_dir
