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
import { getTypedHeader, matchVariableHeader, stripEmoji, } from "@chimera-lab/core";
import { BaseRule } from "../base.js";
/**
 * Typed headers that require a specific parent H2 section.
 * Maps child header name → set of allowed parent header names (emoji-stripped).
 */
const PARENT_REQUIREMENTS = {
    Step: new Set(["Guides"]),
};
export class HeaderEmojiRule extends BaseRule {
    name = "header-emoji";
    description = "Validate header emoji prefixes and inheritance across all levels";
    category = "headers";
    defaultSeverity = "warning";
    check(context) {
        const issues = [];
        const { document } = context;
        const headers = document.headers;
        if (headers.length === 0)
            return issues;
        /**
         * Tracks the canonical emoji (from the typed headers registry) of the
         * nearest parent at each level — used to validate inheritance for custom
         * H3+ headers without relying on the actual emoji written in the document.
         */
        const parentCanonicalEmoji = new Map();
        for (const header of headers) {
            // Use pre-extracted emoji from parser (header.text is already stripped)
            const actualEmoji = header.emoji ?? undefined;
            const cleanText = header.text;
            // Canonical emoji for this header: from registry, not from the document
            const typedHeader = getTypedHeader(cleanText) ?? matchVariableHeader(cleanText);
            const canonicalEmoji = typedHeader?.emoji ?? null;
            // Update parent tracking at this level, clear all deeper levels
            parentCanonicalEmoji.set(header.level, canonicalEmoji);
            for (const lvl of parentCanonicalEmoji.keys()) {
                if (lvl > header.level)
                    parentCanonicalEmoji.delete(lvl);
            }
            if (header.level === 2) {
                // ── H2 ─────────────────────────────────────────────────────────────
                if (!typedHeader)
                    continue; // custom H2 — emoji not required by this rule
                const expected = typedHeader.emoji;
                if (!actualEmoji) {
                    issues.push(this.createIssue(`Header "${cleanText}" is missing emoji prefix. Expected: ${expected}`, header.line, {
                        fix: `Add ${expected} prefix: "${expected} ${cleanText}"`,
                        context: { header: cleanText, expected },
                    }));
                }
                else if (actualEmoji !== expected) {
                    issues.push(this.createIssue(`Header "${cleanText}" has wrong emoji. Found: ${actualEmoji}, expected: ${expected}`, header.line, {
                        fix: `Change emoji to ${expected}`,
                        context: { header: cleanText, found: actualEmoji, expected },
                    }));
                }
            }
            else {
                // ── H3+ ────────────────────────────────────────────────────────────
                const parentH2CanonicalEmoji = parentCanonicalEmoji.get(2) ?? null;
                if (typedHeader) {
                    // Typed or variable header at H3+: validate its own canonical emoji
                    const expected = typedHeader.emoji;
                    if (!actualEmoji) {
                        issues.push(this.createIssue(`H${header.level} typed header "${cleanText}" is missing emoji prefix. Expected: ${expected}`, header.line, {
                            fix: `Add ${expected} prefix`,
                            context: {
                                header: cleanText,
                                expected,
                                headerLevel: header.level,
                            },
                        }));
                    }
                    else if (actualEmoji !== expected) {
                        issues.push(this.createIssue(`H${header.level} typed header "${cleanText}" has wrong emoji. Found: ${actualEmoji}, expected: ${expected}`, header.line, {
                            fix: `Change emoji from '${actualEmoji}' to '${expected}'`,
                            context: {
                                header: cleanText,
                                found: actualEmoji,
                                expected,
                                headerLevel: header.level,
                            },
                        }));
                    }
                    // Check placement requirements (e.g. Step only under Guides)
                    const allowedParents = PARENT_REQUIREMENTS[typedHeader.name];
                    if (allowedParents) {
                        const lastH2 = [...headers]
                            .reverse()
                            .find((h) => h.level === 2 && h.line < header.line);
                        const parentH2Text = stripEmoji(lastH2?.text ?? "");
                        if (parentH2Text && !allowedParents.has(parentH2Text)) {
                            issues.push(this.createIssue(`'${typedHeader.name}' header can only exist under ${[...allowedParents].join(", ")} section, but found under '${parentH2Text}'`, header.line, {
                                context: {
                                    headerName: typedHeader.name,
                                    parentName: parentH2Text,
                                    allowedParents: [...allowedParents],
                                },
                            }));
                        }
                    }
                }
                else {
                    // Custom header at H3+: must inherit the canonical H2 emoji
                    if (!parentH2CanonicalEmoji)
                        continue; // no typed H2 parent → no requirement
                    if (!actualEmoji) {
                        issues.push(this.createIssue(`H${header.level} header missing emoji prefix (should inherit '${parentH2CanonicalEmoji}' from parent section)`, header.line, {
                            fix: `Add '${parentH2CanonicalEmoji}' prefix to header`,
                            context: {
                                expectedEmoji: parentH2CanonicalEmoji,
                                headerText: cleanText,
                                headerLevel: header.level,
                            },
                        }));
                    }
                    else if (actualEmoji !== parentH2CanonicalEmoji) {
                        issues.push(this.createIssue(`H${header.level} header emoji '${actualEmoji}' doesn't match parent section emoji '${parentH2CanonicalEmoji}'`, header.line, {
                            fix: `Change emoji from '${actualEmoji}' to '${parentH2CanonicalEmoji}'`,
                            context: {
                                expectedEmoji: parentH2CanonicalEmoji,
                                actualEmoji,
                                headerText: cleanText,
                                headerLevel: header.level,
                            },
                        }));
                    }
                }
            }
        }
        return issues;
    }
    /**
     * Fix emoji issues on all header levels by adding/correcting prefixes.
     *
     * Handles three issue shapes:
     * 1. H2 typed:       context { header, expected, [found] }
     * 2. H3+ typed/var:  context { header, expected, headerLevel, [found] }
     * 3. H3+ custom:     context { expectedEmoji, headerText, headerLevel, [actualEmoji] }
     */
    fix(context) {
        const issues = this.check(context);
        if (issues.length === 0)
            return null;
        const lines = context.document.content.split("\n");
        let changed = false;
        // Apply fixes from bottom to top to preserve line offsets
        const sortedIssues = [...issues].sort((a, b) => (b.line ?? 0) - (a.line ?? 0));
        for (const issue of sortedIssues) {
            if (!issue.line || !issue.context)
                continue;
            const lineIndex = issue.line - 1;
            const line = lines[lineIndex];
            if (!line)
                continue;
            // Skip placement issues (no emoji fix needed)
            if (issue.context["allowedParents"])
                continue;
            // Determine the expected emoji and header text from issue context
            const expectedEmoji = issue.context["expected"] ??
                issue.context["expectedEmoji"];
            const headerText = issue.context["header"] ??
                issue.context["headerText"];
            const foundEmoji = issue.context["found"] ??
                issue.context["actualEmoji"];
            const headerLevel = issue.context["headerLevel"] ?? 2;
            if (!expectedEmoji || !headerText)
                continue;
            const prefix = "#".repeat(headerLevel) + " ";
            if (!foundEmoji) {
                // Missing emoji — add it
                lines[lineIndex] = `${prefix}${expectedEmoji} ${headerText}`;
            }
            else {
                // Wrong emoji — replace it
                const currentRaw = line.slice(prefix.length);
                lines[lineIndex] = `${prefix}${currentRaw.replace(foundEmoji, expectedEmoji)}`;
            }
            changed = true;
        }
        return changed ? lines.join("\n") : null;
    }
}
//# sourceMappingURL=header-emoji.js.map