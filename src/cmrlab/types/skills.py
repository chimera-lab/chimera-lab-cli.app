"""Agent skills management models.

Following the Agent Skills open standard:
https://github.com/agentskills/agentskills

Agent Skills are folders of instructions, scripts, and resources that Copilot
can load when relevant to improve its performance in specialized tasks.

File Locations:
- Org defaults: {org_root}/.chimera-lab/skills/<skill-name>/
- Repo overrides: {repo}/.github/skills/<skill-name>/

Each skill directory must contain:
- SKILL.md: Markdown file with YAML frontmatter and instructions
- Optional: Scripts, examples, and other resources

Usage:
    skill = SkillDocument.from_directory(Path(".github/skills/doc-generator"))
    if skill:
        print(f"Skill: {skill.frontmatter.name}")
        print(f"Resources: {len(skill.resources)}")
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set

from pydantic import BaseModel, ConfigDict, Field, field_validator

from cmrlab.utils.frontmatter import FrontmatterMissingError, FrontmatterParser


# ============================================================================
# Enums
# ============================================================================


class SkillStatus(str, Enum):
    """Installation/sync status of skill.
    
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


class SkillFrontmatter(BaseModel):
    """YAML frontmatter metadata for SKILL.md files.
    
    Standard frontmatter format:
    ```yaml
    ---
    name: skill-name
    description: What the skill does and when to use it
    license: MIT
    tags: [tag1, tag2]
    version: 1.0.0
    ---
    ```
    
    Required fields:
    - name: Unique identifier (kebab-case)
    - description: When Copilot should use this skill
    
    Optional fields:
    - license: License information
    - tags: Classification tags
    - version: Semantic version
    """

    model_config = ConfigDict(extra="ignore")

    # Required fields
    name: str = Field(
        description="Unique skill identifier (kebab-case)",
        min_length=1
    )
    description: str = Field(
        description="What the skill does and when Copilot should use it",
        min_length=1
    )
    
    # Optional fields
    license: Optional[str] = Field(
        default=None,
        description="License information (e.g., MIT, Apache-2.0)"
    )
    tags: List[str] = Field(
        default_factory=list,
        description="Classification tags for discovery"
    )
    version: Optional[str] = Field(
        default=None,
        description="Skill version (semantic versioning: 1.0.0)"
    )
    dependencies: List[str] = Field(
        default_factory=list,
        description="Required agents or other skills"
    )
    
    @field_validator("name")
    @classmethod
    def validate_name_format(cls, v: str) -> str:
        """Validate name is lowercase with hyphens."""
        if not v.islower() or " " in v:
            raise ValueError("Skill name must be lowercase with hyphens for spaces")
        return v


# ============================================================================
# Skill Document Model
# ============================================================================


class SkillDocument(BaseModel):
    """Agent skill with instructions and optional resources.
    
    Represents a skill directory containing:
    - SKILL.md: Instructions with frontmatter
    - Optional: Scripts, examples, templates, other resources
    
    Attributes:
        frontmatter: Parsed YAML metadata from SKILL.md
        instructions: Markdown body content
        skill_dir: Path to skill directory
        status: Installation/sync status
        resources: List of additional files in skill directory
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    frontmatter: SkillFrontmatter
    instructions: str = Field(
        description="Markdown body with instructions for Copilot"
    )
    skill_dir: Path = Field(
        description="Path to skill directory"
    )
    status: SkillStatus = Field(
        default=SkillStatus.LOCAL,
        description="Installation/sync status"
    )
    resources: List[Path] = Field(
        default_factory=list,
        description="Additional files (scripts, examples, templates)"
    )
    
    @classmethod
    def from_directory(cls, skill_dir: Path) -> Optional['SkillDocument']:
        """Load skill from directory containing SKILL.md.
        
        Args:
            skill_dir: Path to skill directory
            
        Returns:
            SkillDocument instance or None if invalid
            
        Example:
            skill = SkillDocument.from_directory(
                Path(".github/skills/doc-generator")
            )
        """
        if not skill_dir.is_dir():
            return None
        
        skill_file = skill_dir / "SKILL.md"
        if not skill_file.exists():
            return None
        
        try:
            content = skill_file.read_text(encoding="utf-8")
            parse_result = FrontmatterParser.extract(content)
            
            if not parse_result or not parse_result.metadata:
                return None
            
            frontmatter = SkillFrontmatter.model_validate(parse_result.metadata)
            
            # Discover resources (all files except SKILL.md and hidden files)
            resources = [
                f for f in skill_dir.rglob("*")
                if f.is_file() 
                and f.name != "SKILL.md"
                and not f.name.startswith(".")
            ]
            
            return cls(
                frontmatter=frontmatter,
                instructions=parse_result.body.strip(),
                skill_dir=skill_dir,
                status=SkillStatus.LOCAL,
                resources=resources
            )
        except Exception:
            return None
    
    @property
    def skill_name(self) -> str:
        """Get skill name from frontmatter."""
        return self.frontmatter.name
    
    @property
    def skill_file(self) -> Path:
        """Get path to SKILL.md file."""
        return self.skill_dir / "SKILL.md"
    
    def has_resources(self) -> bool:
        """Check if skill has additional resources."""
        return len(self.resources) > 0
    
    def get_resource_types(self) -> Set[str]:
        """Get set of resource file extensions."""
        return {f.suffix for f in self.resources if f.suffix}


# ============================================================================
# Skill Collection Management
# ============================================================================


class SkillCollection(BaseModel):
    """Collection of skills from org or repo.
    
    Manages discovery and organization of skills:
    - Org defaults: .chimera-lab/skills/
    - Repo overrides: .github/skills/
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    skills: Dict[str, SkillDocument] = Field(
        default_factory=dict,
        description="Skills indexed by name"
    )
    source_dir: Path = Field(
        description="Directory containing skills"
    )
    
    @classmethod
    def from_directory(cls, source_dir: Path) -> 'SkillCollection':
        """Load all skills from directory.
        
        Args:
            source_dir: Path to skills directory (.chimera-lab/skills or .github/skills)
            
        Returns:
            SkillCollection with all discovered skills
        """
        skills = {}
        
        if source_dir.exists() and source_dir.is_dir():
            for skill_dir in source_dir.iterdir():
                if not skill_dir.is_dir():
                    continue
                
                skill = SkillDocument.from_directory(skill_dir)
                if skill:
                    skills[skill.skill_name] = skill
        
        return cls(skills=skills, source_dir=source_dir)
    
    def get_skill(self, name: str) -> Optional[SkillDocument]:
        """Get skill by name."""
        return self.skills.get(name)
    
    def list_skills(self) -> List[str]:
        """Get list of skill names."""
        return sorted(self.skills.keys())
    
    def count(self) -> int:
        """Get number of skills."""
        return len(self.skills)
