/**
 * TOC (Table of Contents) Rule
 *
 * Validates and fixes Table of Contents from document headers.
 */
import { emojiToShortcode } from "@chimera-lab/core";
import { BaseRule } from "../base.js";
export class TocRule extends BaseRule {
    name = "toc";
    description = "Generate and validate Table of Contents";
    category = "structure";
    defaultSeverity = "warning";
    check(context) {
        const { document } = context;
        if (document.headers.length === 0) {
            return [];
        }
        const lines = document.content.split("\n");
        const [tocStart, tocEnd] = this.findTocRange(lines);
        if (tocStart < 0) {
            return [];
        }
        const expectedTocLines = this.generateToc(document.headers, context.config);
        const existingTocLines = lines.slice(tocStart, tocEnd);
        if (!this.linesEqual(existingTocLines, expectedTocLines)) {
            return [
                this.createIssue("Table of Contents is outdated", tocStart + 1, {
                    fix: "Update Table of Contents",
                }),
            ];
        }
        return [];
    }
    fix(context) {
        const { document } = context;
        if (document.headers.length === 0) {
            return null;
        }
        const lines = document.content.split("\n");
        const tocLines = this.generateToc(document.headers, context.config);
        const updatedLines = this.updateToc(lines, tocLines);
        const fixedContent = updatedLines.join("\n");
        return fixedContent === document.content ? null : fixedContent;
    }
    generateToc(headers, config) {
        const headerFormat = typeof config["headerFormat"] === "string"
            ? config["headerFormat"]
            : "## :book: Table of Contents";
        const tocHeaders = headers.filter((header) => !/table of contents?/i.test(header.text));
        if (tocHeaders.length === 0) {
            return [headerFormat, ""];
        }
        const firstLevel = tocHeaders[0]?.level ?? 1;
        const lines = [headerFormat, ""];
        for (const header of tocHeaders) {
            const indent = "  ".repeat(Math.max(0, header.level - firstLevel));
            const displayText = header.rawText || header.text;
            const anchor = this.buildAnchor(header);
            lines.push(`${indent}- [${displayText}](${anchor})`);
        }
        lines.push("");
        return lines;
    }
    buildAnchor(header) {
        if (!header.emoji) {
            return `./#${header.slug}`;
        }
        const shortcode = header.emoji.startsWith(":")
            ? header.emoji
            : emojiToShortcode(header.emoji);
        const emojiSlug = shortcode.replace(/^:/, "").replace(/:$/, "");
        return `./#${emojiSlug}-${header.slug}`;
    }
    findTocRange(lines) {
        const tocHeaderPattern = /^##\s+(?:(?::[a-z_]+:|[\u{1F300}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}][\u{FE00}-\u{FE0F}]?)\s+)?table\s+of\s+contents?/iu;
        let tocStart = -1;
        let tocEnd = -1;
        for (let index = 0; index < lines.length; index++) {
            const line = lines[index];
            if (!line || !tocHeaderPattern.test(line.trim())) {
                continue;
            }
            tocStart = index;
            for (let cursor = index + 1; cursor < lines.length; cursor++) {
                const current = lines[cursor]?.trim() ?? "";
                if (current === "---" || current.startsWith("## ")) {
                    tocEnd = cursor;
                    break;
                }
            }
            if (tocEnd < 0) {
                tocEnd = lines.length;
            }
            break;
        }
        return [tocStart, tocEnd];
    }
    updateToc(lines, tocLines) {
        const [tocStart, tocEnd] = this.findTocRange(lines);
        if (tocStart >= 0) {
            return [...lines.slice(0, tocStart), ...tocLines, ...lines.slice(tocEnd)];
        }
        const h1Index = lines.findIndex((line) => /^#\s+/.test(line.trim()));
        if (h1Index < 0) {
            return [...tocLines, ...lines];
        }
        let insertIndex = h1Index + 1;
        if ((lines[insertIndex] ?? "").trim() === "") {
            insertIndex += 1;
        }
        return [...lines.slice(0, insertIndex), ...tocLines, ...lines.slice(insertIndex)];
    }
    linesEqual(left, right) {
        if (left.length !== right.length) {
            return false;
        }
        for (let index = 0; index < left.length; index++) {
            const lhs = (left[index] ?? "").trimEnd();
            const rhs = (right[index] ?? "").trimEnd();
            if (lhs !== rhs) {
                return false;
            }
        }
        return true;
    }
}
//# sourceMappingURL=toc.js.map