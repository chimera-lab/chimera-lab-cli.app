/**
 * Applied Directives In Template Rule
 *
 * Detects directives that have been rendered/applied in a template source repository.
 * Templates must ship with all directives in their pending (unapplied) state so that
 * consumers can instantiate them cleanly. Use `cmr docs render clear` to reset applied
 * directives back to their pending form.
 *
 * This rule only activates when the repo type policy has `isTemplateSource: true`
 * (i.e., repos with `.template` suffix).
 */
import { BaseRule } from "../base.js";
// Matches any directive opening tag that carries the `applied` attribute
const APPLIED_TAG_PATTERN = /<!--\s*<(var|llm|fragment|i18n|cmr|toc|badges|list|table)\b[^>]*?\bapplied\b[^>]*?>\s*-->/g;
function findAppliedTags(content) {
    const results = [];
    const lines = content.split("\n");
    for (let i = 0; i < lines.length; i++) {
        const line = lines[i] ?? "";
        APPLIED_TAG_PATTERN.lastIndex = 0;
        let m;
        while ((m = APPLIED_TAG_PATTERN.exec(line)) !== null) {
            results.push({ match: m[0], line: i + 1 });
        }
    }
    return results;
}
export class AppliedDirectivesInTemplateRule extends BaseRule {
    name = "applied-directives-in-template";
    description = "Detect applied directives in template source repos — templates must ship with pending directives only; run `cmr docs render clear` to reset";
    category = "template";
    defaultSeverity = "error";
    check(context) {
        // Only active for template source repos
        if (!context.repoTypePolicy?.isTemplateSource)
            return [];
        const { content } = context.document;
        return findAppliedTags(content).map(({ match, line }) => this.createIssue(`Applied directive in template source: ${match} — run \`cmr docs render clear\` to reset`, line));
    }
}
//# sourceMappingURL=applied-directives-in-template.js.map