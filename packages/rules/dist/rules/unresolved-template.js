/**
 * Unresolved Template Placeholders Rule
 *
 * Detects pending directives (var, fragment, i18n, llm, cmr, toc, badges) that have
 * not yet been processed.
 *
 * A directive is pending when its opening tag does not contain the `applied`
 * attribute: <!-- <type attr="..."> --> (no `applied`).
 */
import { BaseRule } from "../base.js";
// Matches any opening tag from the supported directive types
// <!-- <type attr="value" ...> -->
// A pending tag has no `applied` attribute.
const OPEN_TAG_PATTERN = /<!--\s*<(var|llm|fragment|i18n|cmr|toc|badges)\b([^>]*?)>\s*-->/g;
/**
 * Find all pending (unapplied) directive opening tags in content.
 */
function findPendingTags(content) {
    const results = [];
    const lines = content.split("\n");
    for (let i = 0; i < lines.length; i++) {
        const line = lines[i] ?? "";
        OPEN_TAG_PATTERN.lastIndex = 0;
        let m;
        while ((m = OPEN_TAG_PATTERN.exec(line)) !== null) {
            const attrsStr = m[2] ?? "";
            // Skip if `applied` is present as a word in the attrs
            if (/\bapplied\b/.test(attrsStr))
                continue;
            results.push({ match: m[0], line: i + 1 });
        }
    }
    return results;
}
export class UnresolvedTemplateRule extends BaseRule {
    name = "unresolved-template";
    description = "Detect pending directives (var, fragment, i18n, llm, cmr, toc, badges) that have not been resolved";
    category = "template";
    defaultSeverity = "warning";
    check(context) {
        const { content } = context.document;
        return findPendingTags(content).map(({ match, line }) => this.createIssue(`Pending directive not applied: ${match}`, line));
    }
}
//# sourceMappingURL=unresolved-template.js.map