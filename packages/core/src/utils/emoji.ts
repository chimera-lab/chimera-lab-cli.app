/**
 * Emoji handling utilities
 *
 * Converts between emoji shortcodes and native Unicode emoji.
 */

/**
 * Common emoji shortcode to Unicode mapping
 */
export const EMOJI_MAP: Record<string, string> = {
  // Documentation
  ":book:": "📖",
  ":books:": "📚",
  ":page_facing_up:": "📄",
  ":memo:": "📝",
  ":clipboard:": "📋",
  ":closed_book:": "📕",

  // Actions
  ":telescope:": "🔭",
  ":rocket:": "🚀",
  ":hammer_and_wrench:": "🛠️",
  ":wrench:": "🔧",
  ":gear:": "⚙️",
  ":toolbox:": "🧰",
  ":test_tube:": "🧪",

  // Navigation
  ":world_map:": "🗺️",
  ":compass:": "🧭",
  ":footprints:": "👣",
  ":link:": "🔗",

  // Status
  ":bulb:": "💡",
  ":question:": "❓",
  ":bug:": "🐛",
  ":warning:": "⚠️",
  ":check_mark:": "✓",
  ":cross_mark:": "✗",

  // Categories
  ":building_construction:": "🏗️",
  ":inbox_tray:": "📥",
  ":keyboard:": "⌨️",
  ":shield:": "🛡️",
  ":balance_scale:": "⚖️",
  ":handshake:": "🤝",
  ":clap:": "👏",
  ":abc:": "🔤",
  ":sos:": "🆘",

  // Folders/Files
  ":file_folder:": "📁",
  ":open_file_folder:": "📂",
};

/**
 * Reverse mapping: Unicode to shortcode
 */
export const SHORTCODE_MAP: Record<string, string> = Object.fromEntries(
  Object.entries(EMOJI_MAP).map(([shortcode, unicode]) => [unicode, shortcode])
);

/**
 * Regex to match emoji shortcodes
 */
const SHORTCODE_REGEX = /^:([a-z_]+):\s*/;

/**
 * Regex to match leading Unicode emoji
 */
const UNICODE_EMOJI_REGEX = /^([\u{1F300}-\u{1F9FF}][\u{FE00}-\u{FE0F}]?\s*)/u;

/**
 * Extract emoji from text
 *
 * @returns Object with text (without emoji) and emoji shortcode
 */
export function extractEmoji(text: string): { text: string; emoji?: string } {
  const trimmed = text.trim();

  // Check for shortcode first
  const shortcodeMatch = SHORTCODE_REGEX.exec(trimmed);
  if (shortcodeMatch?.[1]) {
    return {
      text: trimmed.slice(shortcodeMatch[0].length).trim(),
      emoji: `:${shortcodeMatch[1]}:`,
    };
  }

  // Check for Unicode emoji
  const unicodeMatch = UNICODE_EMOJI_REGEX.exec(trimmed);
  if (unicodeMatch?.[1]) {
    const emoji = unicodeMatch[1].trim();
    const shortcode = SHORTCODE_MAP[emoji];
    return {
      text: trimmed.slice(unicodeMatch[0].length).trim(),
      emoji: shortcode ?? emoji,
    };
  }

  return { text: trimmed };
}

/**
 * Convert shortcode to Unicode emoji
 */
export function shortcodeToEmoji(shortcode: string): string {
  const normalized = shortcode.startsWith(":") ? shortcode : `:${shortcode}:`;
  return EMOJI_MAP[normalized] ?? shortcode;
}

/**
 * Convert Unicode emoji to shortcode
 */
export function emojiToShortcode(emoji: string): string {
  return SHORTCODE_MAP[emoji] ?? emoji;
}

/**
 * Replace all shortcodes in text with Unicode emoji
 */
export function replaceShortcodes(text: string): string {
  return text.replace(/:[a-z_]+:/g, (match) => EMOJI_MAP[match] ?? match);
}

/**
 * Strip all emoji (both shortcodes and Unicode) from text
 */
export function stripEmoji(text: string): string {
  return text
    .replace(/:[a-z_]+:/g, "")
    .replace(/[\u{1F300}-\u{1F9FF}][\u{FE00}-\u{FE0F}]?/gu, "")
    .replace(/\s+/g, " ")
    .trim();
}
