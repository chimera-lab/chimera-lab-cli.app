"""Knowledge management service.

Provides business logic for managing AI agent, prompt, and knowledge documents.
Handles document discovery, installation, updates, and validation.

This service centralizes common logic that was duplicated across
agents.py, prompts.py, and knowledge.py command modules.
"""

from pathlib import Path
from typing import Dict, Optional

from cmrlab.types.agents import (
    AgentDocument,
    DocumentStatus,
    KnowledgeDocument,
    PromptDocument,
)
from cmrlab.utils.frontmatter import FrontmatterError
from cmrlab.utils.patterns import get_agent_patterns, get_prompt_patterns, get_knowledge_patterns


class KnowledgeService:
    """Service for managing agent, prompt, and knowledge documents."""
    
    def __init__(self, org_root: Optional[Path] = None, repo_root: Optional[Path] = None):
        """Initialize knowledge service.
        
        Args:
            org_root: Organization root path (optional, will search if not provided)
            repo_root: Repository root path (optional, will search if not provided)
        """
        self.org_root = org_root or self._find_org_root()
        self.repo_root = repo_root or self._find_repo_root()
    
    def _find_org_root(self) -> Optional[Path]:
        """Find organization root by searching for .chimera-lab/ directory with settings.json or meta.json."""
        current = Path.cwd()
        for parent in [current] + list(current.parents):
            chimera_lab_dir = parent / ".chimera-lab"
            if chimera_lab_dir.exists() and chimera_lab_dir.is_dir():
                # Check for settings.json or meta.json (organization indicators)
                settings_file = chimera_lab_dir / "settings.json"
                meta_file = chimera_lab_dir / "meta.json"
                if settings_file.exists() or meta_file.exists():
                    return parent
                # Also check for .org suffix (backward compatibility)
                if parent.name.endswith(".org"):
                    return parent
        return None
    
    def _find_repo_root(self) -> Optional[Path]:
        """Find repository root by searching for .git/ directory."""
        current = Path.cwd()
        for parent in [current] + list(current.parents):
            git_dir = parent / ".git"
            if git_dir.exists():
                return parent
        return None
    
    # ========================================================================
    # Agent Operations
    # ========================================================================
    
    def discover_agents(self, directory: Optional[Path] = None, repo_path: Optional[Path] = None) -> Dict[str, AgentDocument]:
        """Discover all agent documents in directory using configurable patterns.
        
        Args:
            directory: Directory to search (defaults to org_root/.chimera-lab/agents/)
            repo_path: Repository path for loading patterns (uses directory parent if None)
            
        Returns:
            Dict mapping agent names to AgentDocument instances
        """
        if directory is None:
            if self.org_root is None:
                return {}
            directory = self.org_root / ".chimera-lab" / "agents"
        
        if not directory.exists():
            return {}
        
        # Determine repository path for pattern loading
        if repo_path is None:
            repo_path = directory.parent if directory.parent else Path.cwd()
        
        patterns = get_agent_patterns(repo_path)
        
        agents = {}
        for pattern in patterns:
            for file_path in directory.glob(pattern):
                if not file_path.is_file():
                    continue
                try:
                    agent = AgentDocument.from_file(file_path)
                    agents[agent.frontmatter.name] = agent
                except (FrontmatterError, Exception):
                    # Skip invalid files
                    continue
        
        return agents
    
    def get_agent_status(
        self,
        name: str,
        org_agents: Dict[str, AgentDocument],
        repo_agents: Dict[str, AgentDocument]
    ) -> DocumentStatus:
        """Determine installation status of an agent.
        
        Args:
            name: Agent name
            org_agents: Available agents from org defaults
            repo_agents: Installed agents in repository
            
        Returns:
            DocumentStatus enum value
        """
        org_agent = org_agents.get(name)
        repo_agent = repo_agents.get(name)
        
        if repo_agent is None:
            return DocumentStatus.AVAILABLE
        
        if org_agent is None:
            return DocumentStatus.LOCAL
        
        # Compare versions if both exist
        if repo_agent.frontmatter.version != org_agent.frontmatter.version:
            return DocumentStatus.OUTDATED
        
        # Compare content hashes or modification times
        if repo_agent.file_path and org_agent.file_path:
            repo_mtime = repo_agent.file_path.stat().st_mtime
            org_mtime = org_agent.file_path.stat().st_mtime
            
            if repo_mtime > org_mtime:
                return DocumentStatus.CUSTOMIZED
        
        return DocumentStatus.INSTALLED
    
    def install_agent(
        self,
        name: str,
        org_agents: Dict[str, AgentDocument],
        repo_path: Path,
        force: bool = False
    ) -> bool:
        """Install agent from org defaults to repository.
        
        Args:
            name: Agent name to install
            org_agents: Available agents from org defaults
            repo_path: Repository root path
            force: Force overwrite if exists
            
        Returns:
            True if installed successfully, False otherwise
        """
        agent = org_agents.get(name)
        if agent is None or agent.file_path is None:
            return False
        
        dest_dir = repo_path / ".github" / "agents"
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        dest_file = dest_dir / agent.file_path.name
        
        if dest_file.exists() and not force:
            return False
        
        # Copy file
        import shutil
        shutil.copy2(agent.file_path, dest_file)
        
        return True
    
    def update_agent(
        self,
        name: str,
        org_agents: Dict[str, AgentDocument],
        repo_agents: Dict[str, AgentDocument],
        force: bool = False
    ) -> bool:
        """Update installed agent from org defaults.
        
        Args:
            name: Agent name to update
            org_agents: Available agents from org defaults
            repo_agents: Installed agents in repository
            force: Force update even if customized
            
        Returns:
            True if updated successfully, False otherwise
        """
        org_agent = org_agents.get(name)
        repo_agent = repo_agents.get(name)
        
        if org_agent is None or repo_agent is None:
            return False
        
        if org_agent.file_path is None or repo_agent.file_path is None:
            return False
        
        # Check if customized
        status = self.get_agent_status(name, org_agents, repo_agents)
        if status == DocumentStatus.CUSTOMIZED and not force:
            return False
        
        # Copy file
        import shutil
        shutil.copy2(org_agent.file_path, repo_agent.file_path)
        
        return True
    
    # ========================================================================
    # Prompt Operations
    # ========================================================================
    
    def discover_prompts(self, directory: Optional[Path] = None, repo_path: Optional[Path] = None) -> Dict[str, PromptDocument]:
        """Discover all prompt documents in directory.
        
        Args:
            directory: Directory to search (defaults to org_root/.chimera-lab/prompts/)
            repo_path: Repository root path for pattern loading (defaults to directory parent)
            
        Returns:
            Dict mapping prompt names to PromptDocument instances
        """
        if directory is None:
            if self.org_root is None:
                return {}
            directory = self.org_root / ".chimera-lab" / "prompts"
        
        if not directory.exists():
            return {}
        
        # Use provided repo_path or determine from directory
        if repo_path is None:
            repo_path = directory.parent if directory.parent else Path.cwd()
        patterns = get_prompt_patterns(repo_path)
        
        prompts = {}
        for pattern in patterns:
            for file_path in directory.glob(pattern):
                if not file_path.is_file():
                    continue
                try:
                    prompt = PromptDocument.from_file(file_path)
                    prompts[prompt.frontmatter.name] = prompt
                except (FrontmatterError, Exception):
                    # Skip invalid files
                    continue
        
        return prompts
    
    def get_prompt_status(
        self,
        name: str,
        org_prompts: Dict[str, PromptDocument],
        repo_prompts: Dict[str, PromptDocument]
    ) -> DocumentStatus:
        """Determine installation status of a prompt.
        
        Args:
            name: Prompt name
            org_prompts: Available prompts from org defaults
            repo_prompts: Installed prompts in repository
            
        Returns:
            DocumentStatus enum value
        """
        org_prompt = org_prompts.get(name)
        repo_prompt = repo_prompts.get(name)
        
        if repo_prompt is None:
            return DocumentStatus.AVAILABLE
        
        if org_prompt is None:
            return DocumentStatus.LOCAL
        
        # Compare versions
        if repo_prompt.frontmatter.version != org_prompt.frontmatter.version:
            return DocumentStatus.OUTDATED
        
        # Compare modification times
        if repo_prompt.file_path and org_prompt.file_path:
            repo_mtime = repo_prompt.file_path.stat().st_mtime
            org_mtime = org_prompt.file_path.stat().st_mtime
            
            if repo_mtime > org_mtime:
                return DocumentStatus.CUSTOMIZED
        
        return DocumentStatus.INSTALLED
    
    def install_prompt(
        self,
        name: str,
        org_prompts: Dict[str, PromptDocument],
        repo_path: Path,
        force: bool = False
    ) -> bool:
        """Install prompt from org defaults to repository.
        
        Args:
            name: Prompt name to install
            org_prompts: Available prompts from org defaults
            repo_path: Repository root path
            force: Force overwrite if exists
            
        Returns:
            True if installed successfully, False otherwise
        """
        prompt = org_prompts.get(name)
        if prompt is None or prompt.file_path is None:
            return False
        
        dest_dir = repo_path / ".github" / "prompts"
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        dest_file = dest_dir / prompt.file_path.name
        
        if dest_file.exists() and not force:
            return False
        
        # Copy file
        import shutil
        shutil.copy2(prompt.file_path, dest_file)
        
        return True
    
    def update_prompt(
        self,
        name: str,
        org_prompts: Dict[str, PromptDocument],
        repo_prompts: Dict[str, PromptDocument],
        force: bool = False
    ) -> bool:
        """Update installed prompt from org defaults.
        
        Args:
            name: Prompt name to update
            org_prompts: Available prompts from org defaults
            repo_prompts: Installed prompts in repository
            force: Force update even if customized
            
        Returns:
            True if updated successfully, False otherwise
        """
        org_prompt = org_prompts.get(name)
        repo_prompt = repo_prompts.get(name)
        
        if org_prompt is None or repo_prompt is None:
            return False
        
        if org_prompt.file_path is None or repo_prompt.file_path is None:
            return False
        
        # Check if customized
        status = self.get_prompt_status(name, org_prompts, repo_prompts)
        if status == DocumentStatus.CUSTOMIZED and not force:
            return False
        
        # Copy file
        import shutil
        shutil.copy2(org_prompt.file_path, repo_prompt.file_path)
        
        return True
    
    # ========================================================================
    # Knowledge Operations
    # ========================================================================
    
    def discover_knowledge(self, directory: Optional[Path] = None, repo_path: Optional[Path] = None) -> Dict[str, KnowledgeDocument]:
        """Discover all knowledge documents in directory.
        
        Args:
            directory: Directory to search (defaults to org_root/.chimera-lab/knowledge/)
            repo_path: Repository path for loading patterns (uses directory parent if None)
            
        Returns:
            Dict mapping knowledge names to KnowledgeDocument instances
        """
        if directory is None:
            if self.org_root is None:
                return {}
            directory = self.org_root / ".chimera-lab" / "knowledge"
        
        if not directory.exists():
            return {}
        
        # Determine repository path for pattern loading
        if repo_path is None:
            repo_path = directory.parent if directory.parent else Path.cwd()
        
        patterns = get_knowledge_patterns(repo_path)
        
        knowledge = {}
        for pattern in patterns:
            for file_path in directory.glob(pattern):
                if not file_path.is_file():
                    continue
                try:
                    doc = KnowledgeDocument.from_file(file_path)
                    knowledge[doc.frontmatter.name] = doc
                except (FrontmatterError, Exception):
                    # Skip invalid files
                    continue
        
        return knowledge
    
    def get_knowledge_status(
        self,
        name: str,
        org_knowledge: Dict[str, KnowledgeDocument],
        repo_knowledge: Dict[str, KnowledgeDocument]
    ) -> DocumentStatus:
        """Determine installation status of a knowledge document.
        
        Args:
            name: Knowledge document name
            org_knowledge: Available knowledge from org defaults
            repo_knowledge: Installed knowledge in repository
            
        Returns:
            DocumentStatus enum value
        """
        org_doc = org_knowledge.get(name)
        repo_doc = repo_knowledge.get(name)
        
        if repo_doc is None:
            return DocumentStatus.AVAILABLE
        
        if org_doc is None:
            return DocumentStatus.LOCAL
        
        # Compare versions
        if repo_doc.frontmatter.version != org_doc.frontmatter.version:
            return DocumentStatus.OUTDATED
        
        # Compare modification times
        if repo_doc.file_path and org_doc.file_path:
            repo_mtime = repo_doc.file_path.stat().st_mtime
            org_mtime = org_doc.file_path.stat().st_mtime
            
            if repo_mtime > org_mtime:
                return DocumentStatus.CUSTOMIZED
        
        return DocumentStatus.INSTALLED
    
    def install_knowledge(
        self,
        name: str,
        org_knowledge: Dict[str, KnowledgeDocument],
        repo_path: Path,
        force: bool = False
    ) -> bool:
        """Install knowledge document from org defaults to repository.
        
        Args:
            name: Knowledge document name to install
            org_knowledge: Available knowledge from org defaults
            repo_path: Repository root path
            force: Force overwrite if exists
            
        Returns:
            True if installed successfully, False otherwise
        """
        doc = org_knowledge.get(name)
        if doc is None or doc.file_path is None:
            return False
        
        dest_dir = repo_path / ".github" / "knowledge"
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        dest_file = dest_dir / doc.file_path.name
        
        if dest_file.exists() and not force:
            return False
        
        # Copy file
        import shutil
        shutil.copy2(doc.file_path, dest_file)
        
        return True
    
    def update_knowledge(
        self,
        name: str,
        org_knowledge: Dict[str, KnowledgeDocument],
        repo_knowledge: Dict[str, KnowledgeDocument],
        force: bool = False
    ) -> bool:
        """Update installed knowledge document from org defaults.
        
        Args:
            name: Knowledge document name to update
            org_knowledge: Available knowledge from org defaults
            repo_knowledge: Installed knowledge in repository
            force: Force update even if customized
            
        Returns:
            True if updated successfully, False otherwise
        """
        org_doc = org_knowledge.get(name)
        repo_doc = repo_knowledge.get(name)
        
        if org_doc is None or repo_doc is None:
            return False
        
        if org_doc.file_path is None or repo_doc.file_path is None:
            return False
        
        # Check if customized
        status = self.get_knowledge_status(name, org_knowledge, repo_knowledge)
        if status == DocumentStatus.CUSTOMIZED and not force:
            return False
        
        # Copy file
        import shutil
        shutil.copy2(org_doc.file_path, repo_doc.file_path)
        
        return True
