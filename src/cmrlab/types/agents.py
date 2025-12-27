"""Agent, prompt, and knowledge management models.

Provides typed models for managing AI agents, prompts, and knowledge files:
- YAML frontmatter schemas for metadata
- Agent/Prompt/Knowledge document models
- Org-level defaults and repo-level overrides
- Installation and update tracking
- Header format validation

Architecture:
- Frontmatter: YAML metadata at top of markdown files
- AgentDocument: AI agent definition with role and instructions
- PromptDocument: Reusable prompt template
- KnowledgeDocument: Domain knowledge and reference material
- Collections: Org and repo level management

File Locations:
- Org defaults: {org_root}/.chimera-lab/agents/, prompts/, knowledge/
- Repo overrides: {repo}/.github/agents/, prompts/, knowledge/

Usage:
    agent = AgentDocument.from_file(Path(".github/agents/cli-developer.md"))
    if agent.is_compatible_with("1.0.0"):
        print(f"Agent {agent.frontmatter.name} ready")
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set

from pydantic import BaseModel, ConfigDict, Field, field_validator

from cmrlab.utils.frontmatter import FrontmatterMissingError, FrontmatterParser


# ============================================================================
# Document Types
# ============================================================================


class DocumentType(str, Enum):
    """Type of document for AI system management.
    
    Types:
        - agent: AI agent definition with role and operational instructions
        - prompt: Reusable prompt template for specific tasks
        - knowledge: Domain knowledge and reference documentation
    """

    AGENT = "agent"
    PROMPT = "prompt"
    KNOWLEDGE = "knowledge"


class DocumentStatus(str, Enum):
    """Installation/sync status of document.
    
    Status:
        - available: Available in org defaults but not installed in repo
        - installed: Installed in repo from org defaults
        - customized: Installed and modified from org defaults
        - local: Created locally in repo (not from org defaults)
        - outdated: Installed but newer version available in org
    """

    AVAILABLE = "available"
    INSTALLED = "installed"
    CUSTOMIZED = "customized"
    LOCAL = "local"
    OUTDATED = "outdated"


# ============================================================================
# Frontmatter Schema
# ============================================================================


class Frontmatter(BaseModel):
    """YAML frontmatter metadata for agent/prompt/knowledge documents.
    
    Standard frontmatter format:
    ```yaml
    ---
    name: agent-name
    description: Brief description
    version: 1.0.0
    tags: [tag1, tag2]
    dependencies: [other-agent, required-knowledge]
    ---
    ```
    """

    model_config = ConfigDict(extra="ignore")

    # Required fields
    name: str = Field(
        description="Unique name identifier (kebab-case)",
        min_length=1
    )
    description: str = Field(
        description="Brief description of purpose",
        min_length=1
    )
    version: str = Field(
        description="Semantic version (e.g., 1.0.0)",
        pattern=r"^\d+\.\d+\.\d+$"
    )

    # Optional metadata
    tags: List[str] = Field(
        default_factory=list,
        description="Categorization tags"
    )
    dependencies: List[str] = Field(
        default_factory=list,
        description="Other documents this depends on"
    )
    author: Optional[str] = Field(
        default=None,
        description="Author name or organization"
    )
    created_at: Optional[datetime] = Field(
        default=None,
        description="Creation timestamp"
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        description="Last update timestamp"
    )

    # Agent-specific fields
    role: Optional[str] = Field(
        default=None,
        description="Agent role/responsibility (for agents only)"
    )
    mode: Optional[str] = Field(
        default=None,
        description="Copilot mode identifier (for agents only)"
    )

    # Knowledge-specific fields
    category: Optional[str] = Field(
        default=None,
        description="Knowledge category (for knowledge docs only)"
    )
    references: List[str] = Field(
        default_factory=list,
        description="External references and sources"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate name is kebab-case."""
        if not v.replace("-", "").replace("_", "").isalnum():
            raise ValueError(
                f"Name must be kebab-case alphanumeric: {v}"
            )
        return v

    @field_validator("version")
    @classmethod
    def validate_version(cls, v: str) -> str:
        """Validate semantic version format."""
        parts = v.split(".")
        if len(parts) != 3:
            raise ValueError(
                f"Version must be semver format (X.Y.Z): {v}"
            )
        for part in parts:
            if not part.isdigit():
                raise ValueError(
                    f"Version parts must be numeric: {v}"
                )
        return v

    def compare_version(self, other: str) -> int:
        """Compare version with another version string.
        
        Args:
            other: Version string to compare with
            
        Returns:
            -1 if self < other, 0 if equal, 1 if self > other
        """
        self_parts = [int(p) for p in self.version.split(".")]
        other_parts = [int(p) for p in other.split(".")]
        
        for s, o in zip(self_parts, other_parts):
            if s < o:
                return -1
            elif s > o:
                return 1
        return 0

    def is_newer_than(self, other: str) -> bool:
        """Check if this version is newer than another."""
        return self.compare_version(other) > 0

    def is_compatible_with(self, required: str) -> bool:
        """Check if this version is compatible with required version.
        
        Uses semantic versioning compatibility:
        - Major version must match
        - Minor version must be >= required
        """
        self_parts = [int(p) for p in self.version.split(".")]
        req_parts = [int(p) for p in required.split(".")]
        
        # Major version must match
        if self_parts[0] != req_parts[0]:
            return False
        
        # Minor version must be >= required
        if self_parts[1] < req_parts[1]:
            return False
        
        return True


# ============================================================================
# Header Patterns
# ============================================================================


class HeaderPattern(BaseModel):
    """Header format validation rules for documents.
    
    Ensures consistent document structure with required sections.
    """

    model_config = ConfigDict(extra="ignore")

    required_sections: List[str] = Field(
        default_factory=list,
        description="Required markdown sections (H1/H2 headers)"
    )
    section_order: List[str] = Field(
        default_factory=list,
        description="Expected order of sections (optional)"
    )
    allow_custom_sections: bool = Field(
        default=True,
        description="Whether custom sections are allowed"
    )

    @classmethod
    def for_agent(cls) -> HeaderPattern:
        """Get standard header pattern for agent documents."""
        return cls(
            required_sections=[
                "Role",
                "Main Goal",
                "Limitations",
                "Knowledge Base",
                "Operational Instructions",
                "Success Criteria"
            ],
            section_order=[
                "Role",
                "Main Goal",
                "Limitations",
                "Knowledge Base",
                "Operational Instructions",
                "Success Criteria"
            ],
            allow_custom_sections=True
        )

    @classmethod
    def for_prompt(cls) -> HeaderPattern:
        """Get standard header pattern for prompt documents."""
        return cls(
            required_sections=[
                "Purpose",
                "Input",
                "Output",
                "Examples"
            ],
            section_order=[
                "Purpose",
                "Input",
                "Output",
                "Examples"
            ],
            allow_custom_sections=True
        )

    @classmethod
    def for_knowledge(cls) -> HeaderPattern:
        """Get standard header pattern for knowledge documents."""
        return cls(
            required_sections=[
                "Overview",
                "Key Concepts",
                "References"
            ],
            section_order=[
                "Overview",
                "Key Concepts",
                "Details",
                "Examples",
                "References"
            ],
            allow_custom_sections=True
        )


# ============================================================================
# Document Models
# ============================================================================


class BaseDocument(BaseModel):
    """Base model for all document types (agents, prompts, knowledge).
    
    Common fields and functionality shared across all document types.
    """

    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=True)

    # Metadata
    frontmatter: Frontmatter = Field(
        description="Parsed YAML frontmatter"
    )
    content: str = Field(
        description="Markdown content (without frontmatter)"
    )
    file_path: Optional[Path] = Field(
        default=None,
        description="Path to source file"
    )

    # Status tracking
    status: DocumentStatus = Field(
        default=DocumentStatus.LOCAL,
        description="Installation/sync status"
    )
    checksum: Optional[str] = Field(
        default=None,
        description="Content checksum for change detection"
    )

    @classmethod
    def from_file(
        cls,
        file_path: Path,
        *,
        strict: bool = True,
        status: DocumentStatus = DocumentStatus.LOCAL,
        required_fields: Optional[Iterable[str]] = None,
    ) -> BaseDocument:
        """Load a document from disk and parse its frontmatter."""

        content = file_path.read_text()
        parse_result = FrontmatterParser.extract(
            content,
            strict=strict,
            required_fields=required_fields,
        )
        if not parse_result:
            raise FrontmatterMissingError(f"No frontmatter found in {file_path}")

        frontmatter = Frontmatter.model_validate(parse_result.metadata)
        return cls(
            frontmatter=frontmatter,
            content=parse_result.body.strip(),
            file_path=file_path,
            status=status,
        )

    def get_sections(self) -> Dict[str, str]:
        """Extract markdown sections from content.
        
        Returns:
            Dict mapping section headers to content
        """
        sections = {}
        current_section = None
        current_content = []
        
        for line in self.content.split("\n"):
            if line.startswith("#"):
                # Save previous section
                if current_section:
                    sections[current_section] = "\n".join(current_content).strip()
                
                # Start new section
                current_section = line.lstrip("#").strip()
                current_content = []
            else:
                current_content.append(line)
        
        # Save last section
        if current_section:
            sections[current_section] = "\n".join(current_content).strip()
        
        return sections

    def has_section(self, section: str) -> bool:
        """Check if document has a specific section."""
        sections = self.get_sections()
        return section in sections

    def get_section_content(self, section: str) -> Optional[str]:
        """Get content of a specific section."""
        sections = self.get_sections()
        return sections.get(section)

    def validate_header_pattern(self, pattern: HeaderPattern) -> List[str]:
        """Validate document structure against header pattern.
        
        Args:
            pattern: Header pattern to validate against
            
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        sections = self.get_sections()
        
        # Check required sections
        for required in pattern.required_sections:
            if required not in sections:
                errors.append(f"Missing required section: {required}")
        
        # Check section order if specified
        if pattern.section_order:
            section_list = list(sections.keys())
            ordered_sections = [
                s for s in pattern.section_order if s in section_list
            ]
            
            for i, section in enumerate(ordered_sections):
                expected_idx = section_list.index(section)
                if i > 0:
                    prev_section = ordered_sections[i - 1]
                    prev_idx = section_list.index(prev_section)
                    if expected_idx < prev_idx:
                        errors.append(
                            f"Section '{section}' should come after '{prev_section}'"
                        )
        
        # Check for custom sections if not allowed
        if not pattern.allow_custom_sections:
            allowed = set(pattern.required_sections + pattern.section_order)
            for section in sections.keys():
                if section not in allowed:
                    errors.append(f"Custom section not allowed: {section}")
        
        return errors


class AgentDocument(BaseDocument):
    """AI agent definition document.
    
    Defines an AI agent with role, capabilities, and operational instructions.
    Located in .github/agents/ (repo) or .chimera-lab/agents/ (org).
    """

    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=True)

    @classmethod
    def get_header_pattern(cls) -> HeaderPattern:
        """Get standard header pattern for agents."""
        return HeaderPattern.for_agent()

    def validate_structure(self) -> List[str]:
        """Validate agent document structure."""
        return self.validate_header_pattern(self.get_header_pattern())

    def get_role(self) -> Optional[str]:
        """Get agent role from frontmatter or content."""
        if self.frontmatter.role:
            return self.frontmatter.role
        return self.get_section_content("Role")

    def get_operational_instructions(self) -> Optional[str]:
        """Get operational instructions section."""
        return self.get_section_content("Operational Instructions")


class PromptDocument(BaseDocument):
    """Reusable prompt template document.
    
    Defines a prompt template that can be used across projects.
    Located in .github/prompts/ (repo) or .chimera-lab/prompts/ (org).
    """

    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=True)

    # Prompt-specific fields
    variables: Dict[str, str] = Field(
        default_factory=dict,
        description="Template variables and their descriptions"
    )

    @classmethod
    def get_header_pattern(cls) -> HeaderPattern:
        """Get standard header pattern for prompts."""
        return HeaderPattern.for_prompt()

    def validate_structure(self) -> List[str]:
        """Validate prompt document structure."""
        return self.validate_header_pattern(self.get_header_pattern())

    def extract_variables(self) -> Set[str]:
        """Extract variable placeholders from content.
        
        Finds {variable_name} patterns in content.
        
        Returns:
            Set of variable names found in content
        """
        import re
        pattern = r"\{([a-z_][a-z0-9_]*)\}"
        matches = re.findall(pattern, self.content, re.IGNORECASE)
        return set(matches)

    def render(self, variables: Dict[str, str]) -> str:
        """Render prompt with variable substitution.
        
        Args:
            variables: Variable values to substitute
            
        Returns:
            Rendered prompt content
        """
        content = self.content
        for key, value in variables.items():
            content = content.replace(f"{{{key}}}", value)
        return content


class KnowledgeDocument(BaseDocument):
    """Domain knowledge and reference documentation.
    
    Provides reference information, best practices, and domain knowledge.
    Located in .github/knowledge/ (repo) or .chimera-lab/knowledge/ (org).
    """

    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=True)

    @classmethod
    def get_header_pattern(cls) -> HeaderPattern:
        """Get standard header pattern for knowledge docs."""
        return HeaderPattern.for_knowledge()

    def validate_structure(self) -> List[str]:
        """Validate knowledge document structure."""
        return self.validate_header_pattern(self.get_header_pattern())

    def get_category(self) -> Optional[str]:
        """Get knowledge category from frontmatter."""
        return self.frontmatter.category

    def get_references(self) -> List[str]:
        """Get reference list from frontmatter."""
        return self.frontmatter.references


# ============================================================================
# Collections
# ============================================================================


class DocumentCollection(BaseModel):
    """Collection of documents with management utilities.
    
    Provides methods for managing sets of agents/prompts/knowledge.
    """

    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=True)

    documents: Dict[str, BaseDocument] = Field(
        default_factory=dict,
        description="Documents indexed by name"
    )
    source_path: Optional[Path] = Field(
        default=None,
        description="Source directory path"
    )

    def add(self, document: BaseDocument) -> None:
        """Add document to collection."""
        self.documents[document.frontmatter.name] = document

    def get(self, name: str) -> Optional[BaseDocument]:
        """Get document by name."""
        return self.documents.get(name)

    def get_by_tag(self, tag: str) -> List[BaseDocument]:
        """Get all documents with specific tag."""
        return [
            doc for doc in self.documents.values()
            if tag in doc.frontmatter.tags
        ]

    def get_by_status(self, status: DocumentStatus) -> List[BaseDocument]:
        """Get all documents with specific status."""
        return [
            doc for doc in self.documents.values()
            if doc.status == status
        ]

    def get_outdated(self) -> List[BaseDocument]:
        """Get all outdated documents."""
        return self.get_by_status(DocumentStatus.OUTDATED)

    def get_dependencies(self, name: str) -> List[BaseDocument]:
        """Get all dependencies for a document.
        
        Args:
            name: Document name
            
        Returns:
            List of dependent documents
        """
        doc = self.get(name)
        if not doc:
            return []
        
        deps = []
        for dep_name in doc.frontmatter.dependencies:
            dep = self.get(dep_name)
            if dep:
                deps.append(dep)
        
        return deps

    def validate_dependencies(self, name: str) -> List[str]:
        """Validate all dependencies are available.
        
        Args:
            name: Document name
            
        Returns:
            List of missing dependency names
        """
        doc = self.get(name)
        if not doc:
            return []
        
        missing = []
        for dep_name in doc.frontmatter.dependencies:
            if dep_name not in self.documents:
                missing.append(dep_name)
        
        return missing

    def list_names(self) -> List[str]:
        """Get list of all document names."""
        return list(self.documents.keys())

    def count(self) -> int:
        """Get total document count."""
        return len(self.documents)


class AgentCollection(DocumentCollection):
    """Collection of agent documents."""

    def get_by_role(self, role: str) -> List[AgentDocument]:
        """Get agents by role."""
        return [
            doc for doc in self.documents.values()
            if isinstance(doc, AgentDocument) and doc.frontmatter.role == role
        ]

    def get_by_mode(self, mode: str) -> Optional[AgentDocument]:
        """Get agent by Copilot mode identifier."""
        for doc in self.documents.values():
            if isinstance(doc, AgentDocument) and doc.frontmatter.mode == mode:
                return doc
        return None


class PromptCollection(DocumentCollection):
    """Collection of prompt documents."""

    def get_by_category(self, category: str) -> List[PromptDocument]:
        """Get prompts by category tag."""
        return [
            doc for doc in self.get_by_tag(category)
            if isinstance(doc, PromptDocument)
        ]


class KnowledgeCollection(DocumentCollection):
    """Collection of knowledge documents."""

    def get_by_category(self, category: str) -> List[KnowledgeDocument]:
        """Get knowledge docs by category."""
        return [
            doc for doc in self.documents.values()
            if isinstance(doc, KnowledgeDocument) and doc.get_category() == category
        ]


# ============================================================================
# Installation & Updates
# ============================================================================


class InstallSource(str, Enum):
    """Source location for document installation.
    
    Sources:
        - org: Organization defaults
        - repo: Repository local
        - remote: Remote URL or repository
    """

    ORG = "org"
    REPO = "repo"
    REMOTE = "remote"


class InstallOperation(BaseModel):
    """Installation operation for a document.
    
    Tracks installation from org to repo or updates.
    """

    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=True)

    document_name: str = Field(
        description="Document name being installed"
    )
    document_type: DocumentType = Field(
        description="Type of document"
    )
    source: InstallSource = Field(
        description="Source location"
    )
    source_path: Path = Field(
        description="Source file path"
    )
    target_path: Path = Field(
        description="Target installation path"
    )
    version: str = Field(
        description="Version being installed"
    )
    overwrite: bool = Field(
        default=False,
        description="Whether to overwrite existing file"
    )

    def get_source_document_type(self) -> type[BaseDocument]:
        """Get appropriate document class for type."""
        if self.document_type == DocumentType.AGENT:
            return AgentDocument
        elif self.document_type == DocumentType.PROMPT:
            return PromptDocument
        else:
            return KnowledgeDocument


class UpdateOperation(BaseModel):
    """Update operation for an existing document.
    
    Tracks updates from org defaults to repo installations.
    """

    model_config = ConfigDict(extra="ignore", arbitrary_types_allowed=True)

    document_name: str = Field(
        description="Document name being updated"
    )
    current_version: str = Field(
        description="Currently installed version"
    )
    new_version: str = Field(
        description="New version to install"
    )
    org_path: Path = Field(
        description="Org defaults path"
    )
    repo_path: Path = Field(
        description="Repo installation path"
    )
    has_local_changes: bool = Field(
        default=False,
        description="Whether repo file has local modifications"
    )
    backup_path: Optional[Path] = Field(
        default=None,
        description="Backup path for current version"
    )


class SyncResult(BaseModel):
    """Result of synchronizing documents between org and repo.
    
    Provides summary of sync operations.
    """

    model_config = ConfigDict(extra="ignore")

    success: bool = Field(
        description="Whether sync completed successfully"
    )
    
    # Statistics
    available_count: int = Field(
        default=0,
        description="Documents available in org",
        ge=0
    )
    installed_count: int = Field(
        default=0,
        description="Documents installed in repo",
        ge=0
    )
    updated_count: int = Field(
        default=0,
        description="Documents updated during sync",
        ge=0
    )
    skipped_count: int = Field(
        default=0,
        description="Documents skipped (local changes)",
        ge=0
    )
    
    # Details
    installed: List[str] = Field(
        default_factory=list,
        description="Names of installed documents"
    )
    updated: List[str] = Field(
        default_factory=list,
        description="Names of updated documents"
    )
    skipped: List[str] = Field(
        default_factory=list,
        description="Names of skipped documents"
    )
    errors: List[str] = Field(
        default_factory=list,
        description="Errors encountered"
    )

    def has_errors(self) -> bool:
        """Check if errors occurred."""
        return len(self.errors) > 0
