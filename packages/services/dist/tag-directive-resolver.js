/**
 * Tag Directive Resolver
 *
 * Resolves <!-- tag<type> --> directives by generating content blocks.
 * Supported types:
 *   - toc: Table of Contents from document headers
 *   - submodules: Submodule listing from git submodules
 */
import { emojiToShortcode, MarkdownASTParser } from "@chimera-lab/core";
import { GitClient } from "./git-client.js";
import { PathResolver } from "./path-resolver.js";
/**
 * Tag Directive Resolver
 */
export class TagDirectiveResolver {
    cwd;
    constructor(cwd) {
        this.cwd = cwd;
    }
    /**
     * Resolve a tag directive to markdown content
     */
    async resolve(directive, documentContent) {
        try {
            switch (directive.tagType) {
                case "toc":
                    return this.resolveToc(documentContent ?? "");
                case "submodules":
                    return await this.resolveSubmodules();
                default:
                    return {
                        success: false,
                        error: `Unknown tag type: ${directive.tagType}`,
                    };
            }
        }
        catch (error) {
            return {
                success: false,
                error: error instanceof Error ? error.message : String(error),
            };
        }
    }
    resolveToc(content) {
        const parser = new MarkdownASTParser();
        const doc = parser.parseDocument(content);
        const headers = doc.headers.filter((h) => !/table of contents?/i.test(h.text));
        if (headers.length === 0) {
            return { success: true, content: "_No headers found._" };
        }
        const firstLevel = headers[0]?.level ?? 1;
        const lines = [];
        for (const header of headers) {
            const indent = "  ".repeat(Math.max(0, header.level - firstLevel));
            const displayText = header.rawText || header.text;
            const anchor = this.buildAnchor(header);
            lines.push(`${indent}- [${displayText}](${anchor})`);
        }
        return { success: true, content: lines.join("\n") };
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
    async resolveSubmodules() {
        const git = new GitClient(this.cwd);
        const submodules = await git.listSubmodules();
        if (submodules.length === 0) {
            return { success: true, content: "_No submodules found._" };
        }
        const resolver = new PathResolver();
        const headers = ["Name", "Type", "Path"];
        const rows = submodules.map((sub) => {
            const suffix = resolver.getSuffix(sub.name);
            const displayName = suffix
                ? sub.name.replace(suffix, "")
                : sub.name;
            const typeName = suffix ? suffix.replace(".", "") : "-";
            return [displayName, typeName, `${sub.path}/`];
        });
        const headerRow = `| ${headers.join(" | ")} |`;
        const separatorRow = `| ${headers.map(() => "---").join(" | ")} |`;
        const dataRows = rows.map((row) => `| ${row.join(" | ")} |`);
        return {
            success: true,
            content: [headerRow, separatorRow, ...dataRows].join("\n"),
        };
    }
}
//# sourceMappingURL=tag-directive-resolver.js.map