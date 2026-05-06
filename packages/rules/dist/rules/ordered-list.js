/**
 * Ordered List Rule
 *
 * Validates ordered list numbering is sequential (1, 2, 3...).
 */
import { BaseRule } from "../base.js";
const ORDERED_LIST_PATTERN = /^(\s*)(\d+)\.\s+(.*)$/;
export class OrderedListRule extends BaseRule {
    name = "ordered-list-numbering";
    description = "Ensure ordered lists use sequential numbering";
    category = "formatting";
    defaultSeverity = "info";
    check(context) {
        const issues = [];
        const { document } = context;
        const lines = document.content.split("\n");
        let currentListNumber = 0;
        let currentIndent = null;
        let hadBlankLine = false;
        for (let lineNum = 0; lineNum < lines.length; lineNum++) {
            const line = lines[lineNum];
            const match = ORDERED_LIST_PATTERN.exec(line);
            if (match) {
                const indent = match[1];
                const oldNumber = parseInt(match[2], 10);
                const contentPart = match[3];
                // Check if starting new list
                const isNewList = currentIndent === null || indent !== currentIndent || hadBlankLine;
                if (isNewList) {
                    currentListNumber = 1;
                    currentIndent = indent;
                }
                else {
                    currentListNumber++;
                }
                // Check if fix needed
                if (oldNumber !== currentListNumber) {
                    issues.push(this.createIssue(`List item has number ${oldNumber}, expected ${currentListNumber}`, lineNum + 1, {
                        fix: `Change to: ${indent}${currentListNumber}. ${contentPart}`,
                        context: {
                            indent,
                            expectedNumber: currentListNumber,
                            contentPart,
                        },
                    }));
                }
                hadBlankLine = false;
            }
            else if (line.trim() === "") {
                // Blank line - potential list break
                // Keep tracking
            }
            else {
                // Non-list content
                if (line.startsWith("#")) {
                    // Header ends list
                    currentIndent = null;
                    currentListNumber = 0;
                    hadBlankLine = true;
                }
                else if (currentIndent !== null) {
                    // Check if line is part of list (indented continuation)
                    const minIndent = currentIndent.length + 1;
                    if (!line.startsWith(" ".repeat(minIndent))) {
                        // Not indented enough = ends list
                        hadBlankLine = true;
                    }
                }
                else {
                    hadBlankLine = true;
                }
            }
        }
        return issues;
    }
}
//# sourceMappingURL=ordered-list.js.map