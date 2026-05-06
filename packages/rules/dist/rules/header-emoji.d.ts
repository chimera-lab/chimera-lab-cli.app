/**
 * Header Emoji Rule
 *
 * Validates emoji prefixes for all header levels:
 * - H2 typed headers must have the canonical emoji from the registry.
 * - H3+ typed/variable headers must have their own canonical emoji.
 * - H3+ custom (non-typed) headers must inherit the canonical emoji of their
 *   parent H2 section (using the registry value, not whatever is in the H2).
 * - Validates typed header placement (e.g. Step only under Guides).
 *
 * Supersedes the former header-inheritance rule.
 */
import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";
export declare class HeaderEmojiRule extends BaseRule {
    readonly name = "header-emoji";
    readonly description = "Validate header emoji prefixes and inheritance across all levels";
    readonly category: "headers";
    readonly defaultSeverity: "warning";
    check(context: DocumentContext): Issue[];
    /**
     * Fix emoji issues on all header levels by adding/correcting prefixes.
     *
     * Handles three issue shapes:
     * 1. H2 typed:       context { header, expected, [found] }
     * 2. H3+ typed/var:  context { header, expected, headerLevel, [found] }
     * 3. H3+ custom:     context { expectedEmoji, headerText, headerLevel, [actualEmoji] }
     */
    fix(context: DocumentContext): string | null;
}
//# sourceMappingURL=header-emoji.d.ts.map