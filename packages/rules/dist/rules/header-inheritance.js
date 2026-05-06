/**
 * Header Inheritance Rule
 *
 * Validates H3+ headers inherit parent H2 emoji.
 * Enforces typed header placement (e.g., Step only under Guides).
 */
import { extractEmoji, getTypedHeader, matchVariableHeader, stripEmoji, } from "@chimera-lab/core";
import { BaseRule } from "../base.js";
/**
 * Typed headers that require specific parent sections
 * Maps child header name -> set of allowed parent header names
 */
const PARENT_REQUIREMENTS = {
    Step: new Set(["Guides"]),
};
export class HeaderInheritanceRule extends BaseRule {
    name = "header-inheritance";
    description = "Validate H3+ headers inherit parent emoji and typed header placement";
    category = "headers";
    defaultSeverity = "warning";
    check(context) {
        const issues = [];
        const { document } = context;
        const headers = document.headers;
        if (headers.length === 0)
            return issues;
        // Track current parent headers at each level
        const parentAtLevel = new Map();
        for (const header of headers) {
            const extracted = extractEmoji(header.text);
            const headerEmoji = extracted.emoji ?? null;
            const cleanText = stripEmoji(header.text);
            // Update parent tracking
            parentAtLevel.set(header.level, { emoji: headerEmoji, text: cleanText });
            // Clear deeper levels
            for (const level of parentAtLevel.keys()) {
                if (level > header.level) {
                    parentAtLevel.delete(level);
                }
            }
            // Skip H1 and H2 (they set context, don't inherit)
            if (header.level <= 2) {
                continue;
            }
            // Get parent H2
            const parentH2 = parentAtLevel.get(2);
            if (!parentH2) {
                continue; // No parent H2 - hierarchy issue (handled by hierarchy rule)
            }
            const typedHeader = getTypedHeader(cleanText);
            const variableHeader = matchVariableHeader(cleanText);
            const headerName = typedHeader?.name ?? variableHeader?.name;
            if (headerName) {
                // Check typed header placement
                const allowedParents = PARENT_REQUIREMENTS[headerName];
                if (allowedParents) {
                    const parentName = stripEmoji(parentH2.text);
                    if (!allowedParents.has(parentName)) {
                        issues.push(this.createIssue(`'${headerName}' header can only exist under ${[...allowedParents].join(", ")} section, but found under '${parentName}'`, header.line, {
                            context: {
                                headerName,
                                parentName,
                                allowedParents: [...allowedParents],
                            },
                        }));
                    }
                }
            }
            else {
                // Not a typed header - must inherit parent emoji
                if (parentH2.emoji && !headerEmoji) {
                    issues.push(this.createIssue(`H${header.level} header missing emoji prefix (should inherit '${parentH2.emoji}' from parent)`, header.line, {
                        fix: `Add '${parentH2.emoji}' prefix to header`,
                        context: {
                            expectedEmoji: parentH2.emoji,
                            headerText: header.text,
                            headerLevel: header.level,
                        },
                    }));
                }
                else if (parentH2.emoji && headerEmoji && headerEmoji !== parentH2.emoji) {
                    issues.push(this.createIssue(`H${header.level} header emoji '${headerEmoji}' doesn't match parent emoji '${parentH2.emoji}'`, header.line, {
                        fix: `Change emoji from '${headerEmoji}' to '${parentH2.emoji}'`,
                        context: {
                            expectedEmoji: parentH2.emoji,
                            actualEmoji: headerEmoji,
                            headerText: header.text,
                            headerLevel: header.level,
                        },
                    }));
                }
            }
        }
        return issues;
    }
}
//# sourceMappingURL=header-inheritance.js.map