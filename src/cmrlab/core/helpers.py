"""Shared helper utilities for CLI commands.

This module centralizes small utilities that were previously duplicated
across multiple command modules (path discovery, GitHub headers, fuzzy
repository search). Keeping them here reduces boilerplate and keeps
command files focused on business logic.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from cmrlab.core.path_resolver import PathResolver
from cmrlab.types.repository import RepoModel


def find_org_root(start_path: Optional[Path] = None) -> Optional[Path]:
    """Locate organization root by reusing the PathResolver logic.

    Searches upwards from the provided path (or CWD) looking for the
    chimera-lab organization markers. Falls back to
    ``CHIMERA_LAB_CLI_ORG_PATH`` when necessary.
    """

    # Prefer the shared PathResolver implementation to avoid divergence.
    org_root = PathResolver.find_org_root(start_path=start_path)
    return org_root if org_root and org_root.exists() else None


def find_repo_root(start_path: Optional[Path] = None) -> Optional[Path]:
    """Locate repository root by looking for a .git directory."""

    current = start_path or Path.cwd()
    for parent in [current] + list(current.parents):
        if (parent / ".git").exists():
            return parent
    return None


def get_github_headers() -> Dict[str, str]:
    """Return authenticated headers for GitHub API requests.

    Raises:
        ValueError: When the required environment variable is missing.
    """

    token = os.getenv("CHIMERA_LAB_CLI_GITHUB_API")
    if not token:
        raise ValueError("CHIMERA_LAB_CLI_GITHUB_API environment variable not set")

    return {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }


def fuzzy_search(query: str, repos: Sequence[RepoModel]) -> List[RepoModel]:
    """Fuzzy search repositories by name (case-insensitive).

    Heuristic: exact match > substring match > word-prefix match.
    """

    query_lower = query.lower()

    # Exact match shortcut
    for repo in repos:
        if repo.name.lower() == query_lower:
            return [repo]

    matches: List[RepoModel] = []

    # Substring matches
    for repo in repos:
        if query_lower in repo.name.lower():
            matches.append(repo)

    if matches:
        return matches

    # Word prefix matches
    for repo in repos:
        words = repo.name.lower().split("-")
        if any(word.startswith(query_lower) for word in words):
            matches.append(repo)

    return matches
