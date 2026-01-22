"""File filtering utilities for repository operations.

Provides reusable functions for discovering and filtering files in a repository
while respecting .gitignore rules and excluding files outside the repository.

Used by: cmr repo, cmr docs, and other commands that need to operate on repo files.

KEY FEATURES:
- Respects .gitignore rules using 'git check-ignore'
- Excludes system directories (.git, .github, node_modules, etc.)
- Excludes files in git submodules (external repositories)
- Supports custom file filters (by extension, pattern, etc.)
- All files are validated to be within repository boundaries

TYPICAL USAGE:

    from pathlib import Path
    from cmrlab.core.file_filter import get_markdown_files, get_repo_files

    repo_path = Path('/path/to/repo')
    
    # Get all markdown files (excluding submodules and ignored files)
    md_files = get_markdown_files(repo_path)
    for md_file in md_files:
        process_markdown(md_file)
    
    # Get all files except ignored ones and submodules
    all_files = get_repo_files(repo_path)
    
    # Custom filter: get Python files in src/ directory
    src_py_files = get_repo_files(
        repo_path,
        file_filter=lambda p: p.suffix == '.py' and 'src' in p.parts
    )

FILTERING LAYERS:

1. Repository boundary check: Ensures file is within repo_path
2. Git submodule check: Excludes files in git submodules
3. Pattern exclusion: Checks against DEFAULT_EXCLUDE_PATTERNS
4. .gitignore check: Uses 'git check-ignore' for accurate rules
5. Custom filter: Optional user-supplied filter function

All layers are applied in order, so a file can be excluded by any layer.
"""

from pathlib import Path
from typing import Set, List, Callable, Optional
import subprocess
import logging
from fnmatch import fnmatch

logger = logging.getLogger(__name__)


# Standard directories/patterns to always exclude
DEFAULT_EXCLUDE_PATTERNS = {
    ".git",           # Git internals (not .github - that has docs!)
    ".template",      # Template submodules
    "egg-info",       # Python package metadata
    ".venv",          # Virtual environments
    "node_modules",   # Node dependencies
    ".pytest_cache",  # Pytest cache
    "__pycache__",    # Python cache
    ".coverage",      # Coverage reports
    "dist",           # Build artifacts
    "build",          # Build artifacts
    ".idea",          # IDE config
    ".vscode",        # VS Code config
}


def is_path_in_repo(file_path: Path, repo_path: Path) -> bool:
    """Check if a file is within the repository boundaries.
    
    Args:
        file_path: Path to check
        repo_path: Repository root path
        
    Returns:
        True if file_path is within repo_path, False otherwise
    """
    try:
        file_path.resolve().relative_to(repo_path.resolve())
        return True
    except ValueError:
        return False


def is_excluded_by_pattern(file_path: Path, exclude_patterns: Set[str]) -> bool:
    """Check if a file matches any exclude pattern.
    
    Args:
        file_path: Path to check
        exclude_patterns: Set of directory/file names to exclude
        
    Returns:
        True if file matches any exclude pattern
    """
    return any(
        pattern in file_path.parts
        for pattern in exclude_patterns
    )


def is_excluded_by_gitignore(file_path: Path, repo_path: Path) -> bool:
    """Check if a file is excluded by .gitignore using git check-ignore.
    
    Uses 'git check-ignore' which properly interprets .gitignore rules.
    Falls back to simple pattern matching if git command fails.
    
    Args:
        file_path: Path to check (must be relative to repo or absolute)
        repo_path: Repository root path
        
    Returns:
        True if file is in .gitignore, False otherwise
    """
    try:
        # Get relative path for git check-ignore
        rel_path = file_path.relative_to(repo_path)
        
        result = subprocess.run(
            ["git", "check-ignore", "-q", str(rel_path)],
            cwd=repo_path,
            capture_output=True,
            timeout=5
        )
        
        # Exit code 0 means file is ignored
        return result.returncode == 0
        
    except (subprocess.TimeoutExpired, FileNotFoundError, ValueError):
        # If git command fails, fall back to basic .gitignore parsing
        return _simple_gitignore_check(file_path, repo_path)


def _simple_gitignore_check(file_path: Path, repo_path: Path) -> bool:
    """Simple fallback gitignore check without git command.
    
    Args:
        file_path: Path to check
        repo_path: Repository root path
        
    Returns:
        True if file matches common ignore patterns
    """
    gitignore_path = repo_path / ".gitignore"
    if not gitignore_path.exists():
        return False
    
    try:
        rel_path = file_path.relative_to(repo_path)
        rel_path_str = str(rel_path)
        
        for line in gitignore_path.read_text().splitlines():
            # Skip comments and empty lines
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            
            # Simple pattern matching (not full gitignore syntax)
            pattern = line.rstrip("/")
            
            # Check if pattern matches
            if pattern in rel_path_str:
                return True
            if rel_path_str.startswith(pattern + "/"):
                return True
            if rel_path_str.endswith("/" + pattern):
                return True
                
    except Exception as e:
        logger.debug(f"Error checking gitignore: {e}")
        return False
    
    return False


_submodule_paths_cache: Optional[Set[Path]] = None


def _get_submodule_paths(repo_path: Path) -> Set[Path]:
    """Get paths of all git submodules in the repository.
    
    Reads .gitmodules file to find submodule paths.
    Results are cached per repo_path.
    
    Args:
        repo_path: Repository root path
        
    Returns:
        Set of Path objects pointing to submodule directories
    """
    global _submodule_paths_cache
    
    submodules: Set[Path] = set()
    gitmodules = repo_path / ".gitmodules"
    
    if not gitmodules.exists():
        return submodules
    
    try:
        # Parse .gitmodules to extract submodule paths
        # Format: [submodule "name"]
        #         path = relative/path
        content = gitmodules.read_text()
        current_path = None
        
        for line in content.splitlines():
            line = line.strip()
            
            # Look for path entries
            if line.startswith("path"):
                # Extract path value: "path = .chimera-lab/.template"
                parts = line.split("=")
                if len(parts) == 2:
                    current_path = parts[1].strip().strip('"').strip("'")
                    if current_path:
                        full_path = (repo_path / current_path).resolve()
                        submodules.add(full_path)
    
    except Exception as e:
        logger.debug(f"Error reading .gitmodules: {e}")
    
    return submodules


def is_in_submodule(file_path: Path, repo_path: Path) -> bool:
    """Check if a file is inside a git submodule.
    
    Parses .gitmodules to determine if file is part of a submodule
    (which should be excluded as it's an external repository).
    
    Args:
        file_path: Path to check
        repo_path: Repository root path
        
    Returns:
        True if file is in a submodule, False otherwise
    """
    file_path = file_path.resolve()
    repo_path = repo_path.resolve()
    submodules = _get_submodule_paths(repo_path)
    
    # Check if file is under any submodule path
    for submodule_path in submodules:
        try:
            file_path.relative_to(submodule_path)
            # If no exception, file is within this submodule
            return True
        except ValueError:
            # Not in this submodule, continue
            continue
    
    return False


def get_repo_files(
    repo_path: Path,
    file_filter: Optional[Callable[[Path], bool]] = None,
    exclude_patterns: Optional[Set[str]] = None,
    use_gitignore: bool = True,
) -> List[Path]:
    """Get list of files in repository, excluding ignored/excluded paths.
    
    Args:
        repo_path: Repository root path
        file_filter: Optional custom filter function (e.g., lambda p: p.suffix == ".md")
        exclude_patterns: Set of patterns to exclude (default: DEFAULT_EXCLUDE_PATTERNS)
        use_gitignore: Whether to respect .gitignore rules (default: True)
        
    Returns:
        List of Path objects for files in repository
        
    Example:
        # Get all markdown files
        md_files = get_repo_files(repo_path, lambda p: p.suffix == ".md")
        
        # Get all files except those in .gitignore
        all_files = get_repo_files(repo_path)
        
        # Get files but exclude node_modules
        custom_excludes = DEFAULT_EXCLUDE_PATTERNS | {"node_modules"}
        files = get_repo_files(repo_path, exclude_patterns=custom_excludes)
    """
    if exclude_patterns is None:
        exclude_patterns = DEFAULT_EXCLUDE_PATTERNS.copy()
    
    repo_path = repo_path.resolve()
    files = []
    
    for file_path in repo_path.rglob("*"):
        if not file_path.is_file():
            continue
        
        # Check if within repository
        if not is_path_in_repo(file_path, repo_path):
            continue
        
        # Check if in submodule (external repository)
        if is_in_submodule(file_path, repo_path):
            continue
        
        # Check exclude patterns
        if is_excluded_by_pattern(file_path, exclude_patterns):
            continue
        
        # Check .gitignore
        if use_gitignore and is_excluded_by_gitignore(file_path, repo_path):
            continue
        
        # Apply custom filter
        if file_filter and not file_filter(file_path):
            continue
        
        files.append(file_path)
    
    return sorted(files)


def get_markdown_files(
    repo_path: Path,
    exclude_patterns: Optional[Set[str]] = None,
    use_gitignore: bool = True,
) -> List[Path]:
    """Get all markdown files in repository.
    
    Args:
        repo_path: Repository root path
        exclude_patterns: Set of patterns to exclude (default: DEFAULT_EXCLUDE_PATTERNS)
        use_gitignore: Whether to respect .gitignore rules (default: True)
        
    Returns:
        List of Path objects for markdown files
        
    Example:
        md_files = get_markdown_files(repo_path)
    """
    return get_repo_files(
        repo_path,
        file_filter=lambda p: p.suffix == ".md",
        exclude_patterns=exclude_patterns,
        use_gitignore=use_gitignore,
    )


def get_markdown_files_with_patterns(
    repo_path: Path,
    include_patterns: Optional[List[str]] = None,
    ignore_patterns: Optional[List[str]] = None,
    use_gitignore: bool = True,
) -> List[Path]:
    """Get markdown files matching patterns and excluding ignore patterns.
    
    Args:
        repo_path: Repository root path
        include_patterns: List of glob patterns to include (default: all .md files)
        ignore_patterns: List of glob patterns to ignore
        use_gitignore: Whether to respect .gitignore rules (default: True)
        
    Returns:
        List of Path objects for markdown files
        
    Example:
        # Get all markdown files except in .github
        md_files = get_markdown_files_with_patterns(
            repo_path,
            include_patterns=["**/*.md"],
            ignore_patterns=[".github/**"]
        )
    """
    # Start with all markdown files
    all_files = get_markdown_files(repo_path, use_gitignore=use_gitignore)
    
    # Apply include patterns if specified
    if include_patterns:
        included = set()
        for pattern in include_patterns:
            for file in all_files:
                rel_path = str(file.relative_to(repo_path))
                # Use fnmatch for proper glob pattern matching
                if fnmatch(rel_path, pattern) or fnmatch(file.name, pattern):
                    included.add(file)
        all_files = list(included)
    
    # Apply ignore patterns if specified
    if ignore_patterns:
        filtered = []
        for file in all_files:
            rel_path = str(file.relative_to(repo_path))
            # Use fnmatch for proper glob pattern matching
            # Also check if pattern appears in path for simple string patterns
            should_ignore = False
            for pattern in ignore_patterns:
                # Try fnmatch first (handles wildcards like *.md, .github/**)
                if fnmatch(rel_path, pattern) or fnmatch(file.name, pattern):
                    should_ignore = True
                    break
                # For simple patterns without wildcards, check substring match
                if '*' not in pattern and '?' not in pattern and '[' not in pattern:
                    if pattern in rel_path or pattern in file.name:
                        should_ignore = True
                        break
            
            if not should_ignore:
                filtered.append(file)
        all_files = filtered
    
    return all_files


def get_json_files(
    repo_path: Path,
    exclude_patterns: Optional[Set[str]] = None,
    use_gitignore: bool = True,
) -> List[Path]:
    """Get all JSON files in repository.
    
    Args:
        repo_path: Repository root path
        exclude_patterns: Set of patterns to exclude (default: DEFAULT_EXCLUDE_PATTERNS)
        use_gitignore: Whether to respect .gitignore rules (default: True)
        
    Returns:
        List of Path objects for JSON files
    """
    return get_repo_files(
        repo_path,
        file_filter=lambda p: p.suffix == ".json",
        exclude_patterns=exclude_patterns,
        use_gitignore=use_gitignore,
    )


def get_python_files(
    repo_path: Path,
    exclude_patterns: Optional[Set[str]] = None,
    use_gitignore: bool = True,
) -> List[Path]:
    """Get all Python files in repository.
    
    Args:
        repo_path: Repository root path
        exclude_patterns: Set of patterns to exclude (default: DEFAULT_EXCLUDE_PATTERNS)
        use_gitignore: Whether to respect .gitignore rules (default: True)
        
    Returns:
        List of Path objects for Python files
    """
    return get_repo_files(
        repo_path,
        file_filter=lambda p: p.suffix == ".py",
        exclude_patterns=exclude_patterns,
        use_gitignore=use_gitignore,
    )
