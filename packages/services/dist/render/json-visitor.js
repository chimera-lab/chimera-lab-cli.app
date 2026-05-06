/**
 * JsonVisitor
 *
 * Renders layout directive nodes into plain JavaScript objects — useful for
 * debug output, testing, and future export capabilities.
 */
import { evalBindingAsArray } from "@chimera-lab/core";
export class JsonVisitor {
    visitList(node, scope) {
        const textExpr = node.attrs["text"] ?? "";
        const linkExpr = node.attrs["link"];
        const ordered = node.attrs["order"] === "ordered";
        const texts = evalBindingAsArray(textExpr, scope);
        const links = linkExpr ? evalBindingAsArray(linkExpr, scope) : [];
        return {
            type: "list",
            order: ordered ? "ordered" : "unordered",
            items: texts.map((text, idx) => {
                const link = links[idx];
                return link ? { text, link } : { text };
            }),
        };
    }
    visitTable(node, scope) {
        const columns = Object.entries(node.attrs)
            .filter(([k]) => k !== "applied")
            .map(([key]) => key);
        const colData = Object.entries(node.attrs)
            .filter(([k]) => k !== "applied")
            .map(([, expr]) => evalBindingAsArray(expr, scope));
        const rowCount = Math.max(...colData.map((c) => c.length), 0);
        const rows = [];
        for (let i = 0; i < rowCount; i++) {
            rows.push(colData.map((col) => col[i] ?? ""));
        }
        return { type: "table", columns, rows };
    }
}
//# sourceMappingURL=json-visitor.js.map