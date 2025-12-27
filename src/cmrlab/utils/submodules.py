"""Utilities for discovering submodules and generating README sections."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import re


@dataclass
class SubmoduleInfo:
    """Lightweight representation of a submodule."""

    name: str
    path: Path
    intro: Optional[str]


class SubmodulesSectionBuilder:
    """Builds deterministic markdown sections for repository submodules."""

    def __init__(
        self,
        repo_path: Path,
        heading_level: int = 2,
        skip_template_submodules: bool = True,
    ) -> None:
        self.repo_path = repo_path.resolve()
        self.heading_level = max(1, heading_level)
        self.skip_template_submodules = skip_template_submodules

    def discover_submodules(self) -> List[SubmoduleInfo]:
        """Parse .gitmodules to discover submodules and intros."""
        gitmodules = self.repo_path / ".gitmodules"
        if not gitmodules.exists():
            return []

        entries = self._parse_gitmodules(gitmodules)
        submodules: List[SubmoduleInfo] = []

        for name, rel_path in entries:
            if self.skip_template_submodules and name.endswith(".template"):
                continue

            sub_path = (self.repo_path / rel_path).resolve()
            intro = self._extract_intro(sub_path)
            submodules.append(
                SubmoduleInfo(name=name, path=sub_path, intro=intro)
            )

        return submodules

    def build_section(self, submodules: Optional[List[SubmoduleInfo]] = None) -> Optional[str]:
        """Create a markdown block for submodules.

        Returns None if there are no submodules to render.
        """
        items = submodules if submodules is not None else self.discover_submodules()
        if not items:
            return None

        section_heading = "#" * self.heading_level
        child_heading = "#" * (self.heading_level + 1)

        lines: List[str] = [f"{section_heading} Submodules", ""]

        for info in items:
            lines.append(f"{child_heading} {info.name}")
            if info.intro:
                lines.append(info.intro.strip())
            else:
                lines.append("Description missing.")
            lines.append("")

        # Remove trailing blank line
        while lines and lines[-1] == "":
            lines.pop()

        return "\n".join(lines) + "\n"

    def extract_existing_section(self, content: str) -> Optional[str]:
        """Extract the current submodules section from README content."""
        bounds = self._find_section_bounds(content)
        if not bounds:
            return None

        start, end = bounds
        return content[start:end].strip() + "\n"

    def replace_section(self, content: str, new_section: str) -> str:
        """Replace or append the submodules section in the README content."""
        bounds = self._find_section_bounds(content)
        if not bounds:
            sep = "\n\n" if content.strip() else ""
            return f"{content.rstrip()}" f"{sep}{new_section}".rstrip() + "\n"

        start, end = bounds
        updated = content[:start] + new_section + content[end:]
        return updated.rstrip() + "\n"

    def _parse_gitmodules(self, gitmodules: Path) -> List[tuple[str, Path]]:
        entries: List[tuple[str, Path]] = []
        current: Optional[str] = None

        for raw_line in gitmodules.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if line.startswith("[submodule ") and "\"" in line:
                try:
                    current = line.split("\"", 2)[1]
                except Exception:
                    current = None
                continue

            if line.startswith("path") and current:
                try:
                    _, value = line.split("=", 1)
                    path_value = value.strip()
                    entries.append((current, Path(path_value)))
                except ValueError:
                    pass

        return entries

    def _extract_intro(self, submodule_path: Path) -> Optional[str]:
        readme = submodule_path / "README.md"
        if not readme.exists():
            return None

        try:
            text = readme.read_text(encoding="utf-8")
        except Exception:
            return None

        return self._first_paragraph(text)

    def _first_paragraph(self, content: str) -> Optional[str]:
        lines = content.splitlines()
        paragraph: List[str] = []
        in_paragraph = False

        for line in lines:
            stripped = line.strip()

            if not stripped:
                if in_paragraph and paragraph:
                    break
                continue

            if stripped.startswith("#"):
                if in_paragraph:
                    break
                continue

            paragraph.append(stripped)
            in_paragraph = True

        if not paragraph:
            return None

        return " ".join(paragraph)

    def _find_section_bounds(self, content: str) -> Optional[tuple[int, int]]:
        heading_pattern = rf"(?im)^#{self.heading_level}\\s+.*submodules.*$"
        match = re.search(heading_pattern, content)
        if not match:
            return None

        next_heading_pattern = rf"(?m)^#{{1,{self.heading_level}}}\\s+"
        next_match = re.search(next_heading_pattern, content[match.end():])

        if next_match:
            start = match.start()
            end = match.end() + next_match.start()
            return (start, end)

        return (match.start(), len(content))
