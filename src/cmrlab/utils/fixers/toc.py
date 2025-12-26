"""Table of Contents auto-generator and fixer.

Automatically generates or updates Table of Contents sections in markdown
files based on headers found in the document.
"""

import re
from typing import Tuple, List, Dict

from cmrlab.utils.fixers.base import BaseFixer


class TOCFixer(BaseFixer):
    """Generates or updates Table of Contents in markdown files.
    
    Generates a TOC from all H2+ headers found in the document,
    respecting template-specific rules for position and format.
    """
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Generate or update Table of Contents.
        
        Args:
            content: Original markdown content
            
        Returns:
            Tuple of (fixed_content, 1 if TOC was generated/updated else 0)
        """
        if not self.is_enabled():
            return content, 0
        
        lines = content.split("\n")
        
        # Extract all headers
        headers = self._extract_headers(lines)
        
        if not headers:
            return content, 0
        
        # Generate TOC
        toc_lines = self._generate_toc(headers)
        
        # Find and replace or insert TOC
        lines, was_changed = self._update_toc(lines, toc_lines)
        
        fixed_content = "\n".join(lines)
        
        return fixed_content, (1 if was_changed else 0)
    
    def _extract_headers(self, lines: List[str]) -> List[Tuple[int, str, str]]:
        """Extract headers from markdown.
        
        Args:
            lines: Markdown file lines
            
        Returns:
            List of (level, text, anchor) tuples
        """
        headers = []
        header_pattern = re.compile(r"^#{2,6}\s+(.+)$")
        
        for line in lines:
            match = header_pattern.match(line.strip())
            if match:
                # Count # symbols for level
                level = len(line.strip()) - len(line.strip().lstrip("#"))
                text = match.group(1).strip()
                anchor = self._generate_anchor(text)
                headers.append((level, text, anchor))
        
        return headers
    
    def _generate_anchor(self, text: str) -> str:
        """Generate GitHub-style anchor from header text.
        
        Args:
            text: Header text
            
        Returns:
            Anchor string (lowercase, hyphenated)
        """
        # Remove emoji
        anchor = re.sub(r":[a-z_]+:", "", text)
        # Remove special chars
        anchor = re.sub(r"[^\w\s-]", "", anchor)
        # Lowercase and trim
        anchor = anchor.lower().strip()
        # Replace spaces with hyphens
        anchor = re.sub(r"[\s]+", "-", anchor)
        return anchor
    
    def _generate_toc(self, headers: List[Tuple[int, str, str]]) -> List[str]:
        """Generate TOC lines from headers.
        
        Args:
            headers: List of (level, text, anchor) tuples
            
        Returns:
            List of TOC lines
        """
        if not headers:
            return []
        
        toc_lines = [
            "## :book: Table of Contents",
            "",
        ]
        
        # Track previous level for indentation
        prev_level = headers[0][0]
        
        for level, text, anchor in headers:
            # Calculate indent (2 spaces per level)
            indent = "  " * (level - headers[0][0])
            toc_lines.append(f"{indent}- [{text}](#{anchor})")
            prev_level = level
        
        toc_lines.append("")
        return toc_lines
    
    def _update_toc(
        self, lines: List[str], toc_lines: List[str]
    ) -> Tuple[List[str], bool]:
        """Replace existing TOC or insert new one.
        
        Args:
            lines: Original markdown lines
            toc_lines: Generated TOC lines
            
        Returns:
            Tuple of (updated_lines, was_changed)
        """
        # Find existing TOC
        toc_start = -1
        toc_end = -1
        toc_pattern = re.compile(
            r"^##\s+:?book:?\s+Table\s+of\s+Content",
            re.IGNORECASE
        )
        
        for i, line in enumerate(lines):
            if toc_pattern.match(line.strip()):
                toc_start = i
                # Find end of TOC (next header or blank line followed by header)
                for j in range(i + 1, len(lines)):
                    if lines[j].strip().startswith("##"):
                        toc_end = j
                        break
                break
        
        if toc_start >= 0:
            # Replace existing TOC
            if toc_end < 0:
                toc_end = len(lines)
            
            # Check if content changed
            old_toc = lines[toc_start:toc_end]
            was_changed = old_toc != toc_lines
            
            if was_changed:
                lines = (
                    lines[:toc_start]
                    + toc_lines
                    + lines[toc_end:]
                )
            
            return lines, was_changed
        
        else:
            # Insert new TOC after H1
            h1_index = -1
            for i, line in enumerate(lines):
                if re.match(r"^#\s+", line.strip()):
                    h1_index = i
                    break
            
            if h1_index >= 0:
                # Insert after H1 + blank line
                insert_index = h1_index + 1
                if (
                    insert_index < len(lines)
                    and lines[insert_index].strip() == ""
                ):
                    insert_index += 1
                
                lines = (
                    lines[:insert_index]
                    + toc_lines
                    + lines[insert_index:]
                )
            else:
                # Insert at beginning
                lines = toc_lines + lines
            
            return lines, True
    
    def is_enabled(self) -> bool:
        """Check if TOC generation is enabled."""
        return (
            self.config.validation_rules.toc.enabled
            and self.config.validation_rules.toc.auto_generate
        )
