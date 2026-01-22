"""Validates emoji format - enforces shortcode usage over native emojis.

This validator ensures that all emojis in documentation are written
using shortcode format (:emoji:) instead of native emoji characters.
This provides better consistency across different platforms and editors.

Examples of violations:
- 📁 Project → :file_folder: Project (fixable)
- 🌐 Website → :globe_with_meridians: Website (fixable)
- ✅ Done → :check_mark: Done (fixable)
"""

import re
from pathlib import Path
from typing import Dict, List

from cmrlab.validators.base import BaseValidator
from cmrlab.types.validation import ValidationIssue


class EmojiFormatValidator(BaseValidator):
    """Validates emoji format - requires shortcodes instead of native emojis."""
    
    # Mapping from common native emojis to their shortcodes
    EMOJI_TO_SHORTCODE = {
        "📁": ":file_folder:",
        "📂": ":open_file_folder:",
        "🌐": ":globe_with_meridians:",
        "🔍": ":mag:",
        "📋": ":clipboard:",
        "📄": ":page_facing_up:",
        "📚": ":books:",
        "📖": ":book:",
        "📝": ":memo:",
        "🔗": ":link:",
        "✅": ":check_mark:",
        "❌": ":cross_mark:",
        "⚠️": ":warning:",
        "🚨": ":rotating_light:",
        "💡": ":bulb:",
        "🔧": ":wrench:",
        "⚙️": ":gear:",
        "🎯": ":dart:",
        "📊": ":bar_chart:",
        "📈": ":chart_with_upwards_trend:",
        "📉": ":chart_with_downwards_trend:",
        "🏗️": ":building_construction:",
        "🧪": ":test_tube:",
        "🔬": ":microscope:",
        "⭐": ":star:",
        "🌟": ":star2:",
        "💫": ":dizzy:",
        "⚡": ":zap:",
        "🔥": ":fire:",
        "❄️": ":snowflake:",
        "☀️": ":sunny:",
        "🌙": ":crescent_moon:",
        "☁️": ":cloud:",
        "🌈": ":rainbow:",
        "🎉": ":tada:",
        "🎊": ":confetti_ball:",
        "🏆": ":trophy:",
        "🎖️": ":military_medal:",
        "🏅": ":sports_medal:",
        "🎪": ":circus_tent:",
        "🎭": ":performing_arts:",
        "🎨": ":art:",
        "🎵": ":musical_note:",
        "🎶": ":notes:",
        "🔊": ":loud_sound:",
        "🔇": ":mute:",
        "📢": ":loudspeaker:",
        "📣": ":mega:",
        "🆘": ":sos:",
        "🆔": ":id:",
        "🆕": ":new:",
        "🆙": ":up:",
        "🔝": ":top:",
        "🔚": ":end:",
        "🔙": ":back:",
        "🔛": ":on:",
        "🔜": ":soon:",
        "🔄": ":arrows_counterclockwise:",
        "🔃": ":arrows_clockwise:",
        "🔁": ":repeat:",
        "🔀": ":twisted_rightwards_arrows:",
        "▶️": ":arrow_forward:",
        "⏸️": ":pause_button:",
        "⏹️": ":stop_button:",
        "⏺️": ":record_button:",
        "⏭️": ":next_track_button:",
        "⏮️": ":previous_track_button:",
        "⏯️": ":play_or_pause_button:",
        "🔼": ":arrow_up_small:",
        "🔽": ":arrow_down_small:",
        "➡️": ":arrow_right:",
        "⬅️": ":arrow_left:",
        "⬆️": ":arrow_up:",
        "⬇️": ":arrow_down:",
        "↗️": ":arrow_upper_right:",
        "↘️": ":arrow_lower_right:",
        "↙️": ":arrow_lower_left:",
        "↖️": ":arrow_upper_left:",
        "↕️": ":arrow_up_down:",
        "↔️": ":left_right_arrow:",
        "🔄": ":arrows_counterclockwise:",
        "🔃": ":arrows_clockwise:",
    }
    
    def __init__(self, repo_path: Path, config):
        """Initialize emoji format validator.
        
        Args:
            repo_path: Repository root path
            config: Template configuration
        """
        super().__init__(repo_path, config)
        self.rules = config.validation_rules.emoji_format
    
    def is_enabled(self) -> bool:
        """Check if emoji format validation should run.
        
        Returns:
            True if emoji format validation is enabled
        """
        return self.rules.enabled
    
    def validate(self) -> List[ValidationIssue]:
        """Validate emoji format across all markdown files.
        
        Returns:
            List of validation issues found
        """
        if not self.is_enabled():
            return []
        
        issues = []
        
        # Get all markdown files in the repository
        for md_file in self.get_markdown_files():
            try:
                content = md_file.read_text(encoding="utf-8")
                file_issues = self._validate_file_emojis(content, md_file)
                issues.extend(file_issues)
            except UnicodeDecodeError:
                # Skip binary files
                continue
            except Exception as e:
                # Log error but continue validation
                print(f"Warning: Could not validate emoji format in {md_file}: {e}")
                continue
        
        return issues
    
    def _validate_file_emojis(self, content: str, file_path: Path) -> List[ValidationIssue]:
        """Validate emoji format in a single file.
        
        Args:
            content: File content
            file_path: Path to the file being validated
            
        Returns:
            List of validation issues
        """
        issues = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            # Skip code blocks (basic detection)
            if line.strip().startswith("```") or line.strip().startswith("    "):
                continue
                
            # Find native emojis in the line
            for native_emoji, shortcode in self.EMOJI_TO_SHORTCODE.items():
                if native_emoji in line:
                    # Find all positions where this emoji occurs
                    pos = 0
                    while True:
                        pos = line.find(native_emoji, pos)
                        if pos == -1:
                            break
                        
                        issues.append(ValidationIssue(
                            file_path=str(file_path),
                            line_number=line_num,
                            column=pos + 1,
                            severity="WARNING",
                            check_type="EMOJI_FORMAT_NATIVE",
                            message=f"Native emoji '{native_emoji}' should use shortcode '{shortcode}'",
                            fixable=True
                        ))
                        
                        pos += len(native_emoji)
        
        return issues
    
    def fix_file(self, file_path: Path) -> int:
        """Fix emoji format issues in a file.
        
        Args:
            file_path: Path to file to fix
            
        Returns:
            Number of fixes applied
        """
        try:
            content = file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            return 0
        
        original_content = content
        fixes_applied = 0
        
        # Replace all native emojis with shortcodes
        for native_emoji, shortcode in self.EMOJI_TO_SHORTCODE.items():
            if native_emoji in content:
                count_before = content.count(native_emoji)
                content = content.replace(native_emoji, shortcode)
                count_after = content.count(native_emoji)
                fixes_applied += count_before - count_after
        
        # Write back only if changes were made
        if content != original_content:
            file_path.write_text(content, encoding="utf-8")
        
        return fixes_applied
