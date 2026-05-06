/**
 * Layout Directives Rule
 *
 * Validates `<list>` and `<table>` layout directives in markdown documents.
 *
 * Checks performed:
 *  1. Pending (unapplied) layout directives → warning (same policy as
 *     `unresolved-template`).
 *  2. `<list>` without a required `text` attribute → error.
 *  3. `<table>` with no column attributes defined → error.
 *  4. Unclosed layout tags (parse errors) → error with position.
 */
import { parseLayoutDirectives } from "@chimera-lab/core";
import { BaseRule } from "../base.js";
export class LayoutDirectivesRule extends BaseRule {
    name = "layout-directives";
    description = "Validate <list> and <table> layout directives (required attrs, unclosed tags)";
    category = "template";
    defaultSeverity = "error";
    check(context) {
        const { content } = context.document;
        const issues = [];
        // ── 1. Parse the layout directive AST ────────────────────────────────────
        let nodes;
        try {
            nodes = parseLayoutDirectives(content);
        }
        catch (err) {
            // DirectiveParseError carries a line number
            const parseErr = err;
            issues.push(this.createIssue(`Layout directive parse error: ${parseErr.message}`, parseErr.line ?? undefined, { severity: "error" }));
            return issues;
        }
        for (const node of nodes) {
            // Compute 1-based line number from raw offset
            const line = lineOfOffset(content, node.range.start);
            if (node.type === "list") {
                // ── 2. Pending <list> ─────────────────────────────────────────────
                if (!node.applied) {
                    issues.push(this.createIssue("Pending <list> directive has not been applied", line, {
                        severity: "warning",
                    }));
                }
                // ── 3. Missing required `text` attribute ──────────────────────────
                if (!node.attrs["text"]) {
                    issues.push(this.createIssue('<list> is missing required attribute "text"', line, { severity: "error" }));
                }
            }
            else if (node.type === "table") {
                // ── 4. Pending <table> ────────────────────────────────────────────
                if (!node.applied) {
                    issues.push(this.createIssue("Pending <table> directive has not been applied", line, {
                        severity: "warning",
                    }));
                }
                // ── 5. No column attributes ───────────────────────────────────────
                const columnAttrs = Object.keys(node.attrs).filter((k) => k !== "applied");
                if (columnAttrs.length === 0) {
                    issues.push(this.createIssue("<table> has no column attributes defined", line, {
                        severity: "error",
                    }));
                }
            }
        }
        return issues;
    }
}
// ─── Helpers ──────────────────────────────────────────────────────────────────
/** Return the 1-based line number for a byte offset in `content`. */
function lineOfOffset(content, offset) {
    let line = 1;
    for (let i = 0; i < offset && i < content.length; i++) {
        if (content[i] === "\n")
            line++;
    }
    return line;
}
//# sourceMappingURL=layout-directives.js.map