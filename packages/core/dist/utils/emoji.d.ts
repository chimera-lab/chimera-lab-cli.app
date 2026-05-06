/**
 * Emoji handling utilities
 *
 * Canonical contract:
 * - Internal representation uses shortcode tokens (:emoji_name:)
 * - Rendering to glyphs is delegated to node-emoji
 */
export type EmojiRenderMode = "emoji" | "shortcode";
/**
 * Convert shortcode to rendered emoji glyph.
 */
export declare function shortcodeToEmoji(shortcode: string): string;
/**
 * Convert emoji glyph or shortcode to canonical shortcode token.
 */
export declare function emojiToShortcode(value: string): string;
/**
 * Render all shortcode tokens in text.
 */
export declare function replaceShortcodes(text: string): string;
/**
 * Normalize text to shortcode-only representation.
 */
export declare function normalizeToShortcodes(text: string): string;
/**
 * Render text for user output.
 */
export declare function renderEmojiText(text: string, mode?: EmojiRenderMode): string;
/**
 * Extract emoji from text
 *
 * @returns Object with text (without emoji) and emoji shortcode
 */
export declare function extractEmoji(text: string): {
    text: string;
    emoji?: string;
};
/**
 * Strip all emoji from text by normalizing first and removing shortcode tokens.
 */
export declare function stripEmoji(text: string): string;
//# sourceMappingURL=emoji.d.ts.map