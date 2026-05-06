/**
 * Link Format Rule
 *
 * Validates that links use proper markdown format.
 */
import { BaseRule } from "../base.js";
export class LinkFormatRule extends BaseRule {
    name = "link-format";
    description = "Check that links use proper markdown format";
    category = "links";
    defaultSeverity = "info";
    check(context) {
        const issues = [];
        const { document } = context;
        // Check for bare URLs in content (not inside code blocks)
        const lines = document.content.split("\n");
        const codeBlockLines = new Set();
        // Mark lines inside code blocks
        for (const block of document.codeBlocks) {
            for (let i = block.startLine; i <= block.endLine; i++) {
                codeBlockLines.add(i);
            }
        }
        // Regex for bare URLs
        const bareUrlRegex = /(?<![(\[])(https?:\/\/[^\s)>\]]+)(?![)\]])/g;
        for (let i = 0; i < lines.length; i++) {
            const lineNum = i + 1;
            // Skip code block lines
            if (codeBlockLines.has(lineNum))
                continue;
            const line = lines[i];
            if (!line)
                continue;
            let match;
            while ((match = bareUrlRegex.exec(line)) !== null) {
                const url = match[0];
                // Skip if it's part of a markdown link already
                const beforeMatch = line.slice(0, match.index);
                if (beforeMatch.endsWith("](") || beforeMatch.endsWith("]: ")) {
                    continue;
                }
                issues.push(this.createIssue(`Bare URL found: "${url}" - should use markdown link format`, lineNum, {
                    fix: `Convert to: [descriptive text](${url})`,
                    context: { url },
                }));
            }
        }
        // Check for empty link text
        for (const link of document.links) {
            if (!link.text.trim()) {
                issues.push(this.createIssue(`Link has empty text: "${link.href}"`, link.line, {
                    severity: "warning",
                    fix: "Add descriptive text to link",
                    context: { href: link.href },
                }));
            }
        }
        return issues;
    }
}
//# sourceMappingURL=link-format.js.map