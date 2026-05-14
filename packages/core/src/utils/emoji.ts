/**
 * Emoji handling utilities
 *
 * Canonical contract:
 * - Internal representation uses shortcode tokens (:emoji_name:)
 * - Rendering to glyphs is delegated to node-emoji
 */

import * as nodeEmoji from "node-emoji";

/**
 * Regex to match emoji shortcodes
 */
const SHORTCODE_REGEX = /:([a-z0-9_+-]+):/gi;
const LEADING_SHORTCODE_REGEX = /^:([a-z0-9_+-]+):\s*/i;

export type EmojiRenderMode = "emoji" | "shortcode";

/**
 * Aliases mapped to node-emoji canonical names.
 */
const SHORTCODE_ALIASES: Record<string, string> = {
  book: "open_book",
  check_mark: "white_check_mark",
  cross_mark: "x",
  balance_scale: "scales",
};

/**
 * Reverse aliases used to keep canonical shortcodes in project code.
 */
const CANONICAL_SHORTCODES: Record<string, string> = {
  white_check_mark: "check_mark",
  x: "cross_mark",
  scales: "balance_scale",
};

function normalizeShortcodeToken(shortcode: string): string {
  const trimmed = shortcode
    .trim()
    .replace(/^:+|:+$/g, "")
    .toLowerCase();
  return `:${trimmed}:`;
}

function resolveNodeEmojiName(shortcode: string): string {
  const normalized = normalizeShortcodeToken(shortcode).slice(1, -1);
  return SHORTCODE_ALIASES[normalized] ?? normalized;
}

/**
 * Convert shortcode to rendered emoji glyph.
 */
export function shortcodeToEmoji(shortcode: string): string {
  const normalized = normalizeShortcodeToken(shortcode);
  const resolvedName = resolveNodeEmojiName(normalized);
  const rendered = nodeEmoji.get(resolvedName);
  if (!rendered) {
    return normalized;
  }
  return rendered === `:${resolvedName}:` ? normalized : rendered;
}

/**
 * Convert emoji glyph or shortcode to canonical shortcode token.
 */
export function emojiToShortcode(value: string): string {
  const normalized = normalizeToShortcodes(value);
  const exact = normalized.match(/^:([a-z0-9_+-]+):$/i);
  if (!exact?.[1]) {
    return value;
  }

  const canonical = CANONICAL_SHORTCODES[exact[1]] ?? exact[1];
  return `:${canonical}:`;
}

/**
 * Render all shortcode tokens in text.
 */
export function replaceShortcodes(text: string): string {
  return text.replace(SHORTCODE_REGEX, (match) => shortcodeToEmoji(match));
}

/**
 * Unescape markdown backslash-escapes for characters allowed inside emoji
 * shortcodes (`_`, `+`, `-`). In CommonMark these are literal characters
 * regardless of the leading backslash, so unescaping them before shortcode
 * matching is semantically safe and lets us recognise headers whose source
 * was rendered with markdown escaping (e.g. `:building\_construction:`).
 */
function unescapeShortcodeChars(text: string): string {
  return text.replace(/\\([_+-])/g, "$1");
}

/**
 * Normalize text to shortcode-only representation.
 */
export function normalizeToShortcodes(text: string): string {
  const unescaped = unescapeShortcodeChars(text);
  const unemojified = nodeEmoji.unemojify(unescaped);
  return unemojified.replace(SHORTCODE_REGEX, (_, group: string) => {
    const lower = String(group).toLowerCase();
    const canonical = CANONICAL_SHORTCODES[lower] ?? lower;
    return `:${canonical}:`;
  });
}

/**
 * Render text for user output.
 */
export function renderEmojiText(text: string, mode: EmojiRenderMode = "emoji"): string {
  if (mode === "shortcode") {
    return normalizeToShortcodes(text);
  }

  return replaceShortcodes(normalizeToShortcodes(text));
}

/**
 * Extract emoji from text
 *
 * @returns Object with text (without emoji) and emoji shortcode
 */
export function extractEmoji(text: string): { text: string; emoji?: string } {
  const trimmed = normalizeToShortcodes(text.trim());

  const shortcodeMatch = LEADING_SHORTCODE_REGEX.exec(trimmed);
  if (shortcodeMatch?.[1]) {
    const canonical = CANONICAL_SHORTCODES[shortcodeMatch[1]] ?? shortcodeMatch[1];
    return {
      text: trimmed.slice(shortcodeMatch[0].length).trim(),
      emoji: `:${canonical}:`,
    };
  }

  return { text: trimmed };
}

/**
 * Strip all emoji from text by normalizing first and removing shortcode tokens.
 */
export function stripEmoji(text: string): string {
  return normalizeToShortcodes(text).replace(SHORTCODE_REGEX, "").replace(/\s+/g, " ").trim();
}
