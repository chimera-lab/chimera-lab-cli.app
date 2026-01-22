"""Link validator and corrector for documentation.

Validates and fixes links to ensure they:
- Contain emoji prefixes
- Reference valid anchors
- Use correct markdown link format
"""

import re
from typing import Tuple

from cmrlab.utils.fixers.base import BaseFixer


class LinkFixer(BaseFixer):
    """Fixes common link issues in markdown files."""
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Fix link issues.
        
        Currently fixes:
        - Adds emoji prefixes to file links in References sections
        - Ensures proper link format [:emoji: path](path)
        - Also fixes standalone links outside References sections
        
        Args:
            content: Original markdown content
            
        Returns:
            Tuple of (fixed_content, num_fixes_applied)
        """
        if not self.is_enabled():
            return content, 0

        lines = content.split("\n")
        fixes_count = 0
        
        # Look for References sections and any markdown links
        in_references_section = False
        
        for i, line in enumerate(lines):
            # Detect References section
            if re.match(r"^##\s*:books:\s*References", line):
                in_references_section = True
                continue
            elif line.startswith("##") and ":books:" not in line:
                in_references_section = False
                continue
            
            # Fix links in References sections OR standalone links
            if line.strip().startswith("- [") or (in_references_section and line.strip().startswith("- [")):
                # Extract link pattern [text](url)
                link_match = re.match(r"^(\s*- )\[([^\]]+)\]\(([^)]+)\)(.*)$", line)
                
                if link_match:
                    indent = link_match.group(1)
                    link_text = link_match.group(2)
                    link_url = link_match.group(3)
                    suffix = link_match.group(4)
                    
                    # Skip if already has emoji shortcode
                    if link_text.startswith(":"):
                        continue
                        
                    # Skip if URL (not file)
                    if link_url.startswith(("http://", "https://", "mailto:")):
                        # Add :link: prefix for URLs
                        if not link_text.startswith(":link:"):
                            new_text = f":link: {link_text}"
                            lines[i] = f"{indent}[{new_text}]({link_url})"
                            fixes_count += 1
                    else:
                        # Add :page_facing_up: prefix for files
                        if not link_text.startswith(":page_facing_up:"):
                            new_text = f":page_facing_up: {link_url}"  # Use URL as text for StrictSections compliance
                            lines[i] = f"{indent}[{new_text}]({link_url})"
                            fixes_count += 1
        
        fixed_content = "\n".join(lines)
        return fixed_content, fixes_count
    
    def is_enabled(self) -> bool:
        """Check if link fixing is enabled."""
        return self.config.validation_rules.links.enabled
