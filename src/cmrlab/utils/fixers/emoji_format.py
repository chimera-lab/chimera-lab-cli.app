"""Fixer for emoji format issues - converts native emojis to shortcodes.

This fixer converts native emoji characters to their shortcode equivalents
to ensure consistency across platforms and editors.
"""

import time
from pathlib import Path
from typing import Tuple

from cmrlab.utils.fixers.base import BaseFixer


class EmojiFormatFixer(BaseFixer):
    """Fixes emoji format by converting native emojis to shortcodes."""
    
    # Same mapping as in the validator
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
    }
    
    def is_enabled(self) -> bool:
        """Check if emoji format fixing should run.
        
        Returns:
            True if emoji format fixing is enabled
        """
        return self.config.validation_rules.emoji_format.enabled
    
    def fix(self, content: str) -> Tuple[str, int]:
        """Fix emoji format in content.
        
        Args:
            content: Original markdown content
            
        Returns:
            Tuple of (fixed_content, number_of_fixes)
        """
        if not self.is_enabled():
            return content, 0
        
        fixed_content = content
        total_fixes = 0
        
        # Replace all native emojis with shortcodes
        for native_emoji, shortcode in self.EMOJI_TO_SHORTCODE.items():
            count_before = fixed_content.count(native_emoji)
            if count_before > 0:
                fixed_content = fixed_content.replace(native_emoji, shortcode)
                count_after = fixed_content.count(native_emoji)
                fixes_applied = count_before - count_after
                total_fixes += fixes_applied
        
        return fixed_content, total_fixes
