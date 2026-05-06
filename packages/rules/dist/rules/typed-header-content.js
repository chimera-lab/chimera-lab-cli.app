/**
 * Typed Header Content Rule
 *
 * Validates H2 headers against the typed headers registry.
 */
import { listTypedHeaders, listVariableHeaders, getTypedHeader, matchVariableHeader, stripEmoji, parseFrontmatter, } from "@chimera-lab/core";
import { BaseRule } from "../base.js";
import { isRecord } from "../type-guards.js";
/**
 * Get suggestions for similar typed headers
 */
function getSuggestions(text, maxSuggestions = 3) {
    const textLower = text.toLowerCase();
    const suggestions = [];
    // Keep suggestions in sync with canonical typed registry
    const knownHeaders = listTypedHeaders();
    for (const name of knownHeaders) {
        // Check prefix match
        if (textLower.length >= 3 &&
            name.toLowerCase().startsWith(textLower.slice(0, 3))) {
            suggestions.push(name);
            if (suggestions.length >= maxSuggestions)
                break;
            continue;
        }
        // Check if text contains header name or vice versa
        if (textLower.includes(name.toLowerCase()) || name.toLowerCase().includes(textLower)) {
            suggestions.push(name);
            if (suggestions.length >= maxSuggestions)
                break;
        }
    }
    // Check for variable headers
    if (text.includes(":")) {
        const prefix = text.split(":")[0]?.trim().toLowerCase();
        for (const varHeader of listVariableHeaders()) {
            if (varHeader.toLowerCase() === prefix) {
                suggestions.push(`${varHeader}: <description>`);
                break;
            }
        }
    }
    return suggestions.slice(0, maxSuggestions);
}
export class TypedHeaderContentRule extends BaseRule {
    name = "typed-header-content";
    description = "Validate headers against typed headers registry (H2 must be typed; typed headers at any level are validated)";
    category = "headers";
    defaultSeverity = "error";
    check(context) {
        const issues = [];
        const { document, config } = context;
        const documentHeaders = document.headers;
        // Merge global config with per-file frontmatter overrides
        const fmConfig = this.getFrontmatterConfig(document.content);
        const mergedConfig = fmConfig ? { ...config, ...fmConfig } : config;
        // Check if enforcement is enabled
        const validation = isRecord(mergedConfig["validation"]) ? mergedConfig["validation"] : undefined;
        const headerSettings = validation && isRecord(validation["headers"]) ? validation["headers"] : undefined;
        const enforceTypedHeaders = typeof headerSettings?.["enforceTypedHeaders"] === "boolean"
            ? headerSettings["enforceTypedHeaders"]
            : true;
        const allowCustomHeaders = typeof headerSettings?.["allowCustomHeaders"] === "boolean"
            ? headerSettings["allowCustomHeaders"]
            : false;
        if (!enforceTypedHeaders || allowCustomHeaders) {
            return issues;
        }
        for (const header of documentHeaders) {
            const cleanText = stripEmoji(header.text);
            // Skip Table of Contents (special case)
            if (cleanText.toLowerCase() === "table of contents" ||
                cleanText.toLowerCase() === "toc") {
                continue;
            }
            // Valid if it matches the typed headers registry at any level
            if (getTypedHeader(cleanText)) {
                continue;
            }
            // Valid if it matches a variable header pattern (e.g., "Step: Configure")
            if (matchVariableHeader(cleanText)) {
                continue;
            }
            // H3+ custom headers are allowed — only H2 must be typed
            if (header.level !== 2) {
                continue;
            }
            // Unknown H2 header
            const suggestions = getSuggestions(cleanText);
            let message = `H2 header '${cleanText}' is not a recognized typed header`;
            if (suggestions.length > 0) {
                message += `. Did you mean: ${suggestions.join(", ")}?`;
            }
            issues.push(this.createIssue(message, header.line, {
                context: {
                    headerText: cleanText,
                    rawText: header.rawText,
                    suggestions,
                },
            }));
        }
        return issues;
    }
    fix(context) {
        // Run check to get issues
        const issues = this.check(context);
        if (issues.length === 0)
            return null;
        // Split content into lines
        const lines = context.document.content.split('\n');
        let changed = false;
        // Sort issues by line descending (bottom-to-top processing)
        const sortedIssues = [...issues].sort((a, b) => (b.line ?? 0) - (a.line ?? 0));
        for (const issue of sortedIssues) {
            const headerText = issue.context?.headerText;
            if (typeof headerText !== 'string')
                continue;
            // Find unambiguous fix using precise containment matching
            const match = this.findUnambiguousFix(headerText);
            if (!match)
                continue;
            // Get the line (0-indexed)
            if (issue.line === undefined)
                continue;
            const lineIndex = issue.line - 1;
            if (lineIndex < 0 || lineIndex >= lines.length)
                continue;
            // Look up match's canonical emoji
            const typedHeader = getTypedHeader(match);
            const canonicalEmoji = typedHeader?.emoji;
            // Rebuild the line
            if (canonicalEmoji) {
                lines[lineIndex] = `## ${canonicalEmoji} ${match}`;
            }
            else {
                lines[lineIndex] = `## ${match}`;
            }
            changed = true;
        }
        return changed ? lines.join('\n') : null;
    }
    /**
     * Find an unambiguous typed header match for an invalid header text.
     * Uses precise containment matching (not fuzzy prefix).
     * Returns the typed header name if exactly one match, null otherwise.
     */
    findUnambiguousFix(text) {
        const textLower = text.toLowerCase();
        const knownHeaders = listTypedHeaders();
        const variableHeaders = listVariableHeaders();
        // Strategy 1: The invalid text contains exactly one typed header name
        // e.g. "Configuration Guide" contains "Configuration"
        const containMatches = knownHeaders.filter((name) => textLower.includes(name.toLowerCase()));
        if (containMatches.length === 1)
            return containMatches[0];
        // Strategy 2: Exactly one typed header name contains the invalid text
        // e.g. "Config" is contained in "Configuration"
        if (textLower.length >= 4) {
            const reverseMatches = knownHeaders.filter((name) => name.toLowerCase().includes(textLower));
            if (reverseMatches.length === 1)
                return reverseMatches[0];
        }
        // Strategy 3: Check variable headers — text starts with a variable header prefix
        // e.g. "Step: Configure" matches "Step: <description>"
        if (text.includes(':')) {
            const prefix = text.split(':')[0]?.trim().toLowerCase();
            if (prefix) {
                const varMatches = variableHeaders.filter((v) => v.toLowerCase() === prefix);
                // Variable headers are kept as-is (user text is correct form)
                // No auto-fix for variable headers
            }
        }
        return null;
    }
    /**
     * Extract validation config from document frontmatter (if present).
     */
    getFrontmatterConfig(content) {
        try {
            const { frontmatter } = parseFrontmatter(content);
            if (frontmatter && typeof frontmatter === 'object' && Object.keys(frontmatter).length > 0) {
                return frontmatter;
            }
        }
        catch {
            // Ignore parse errors
        }
        return null;
    }
}
//# sourceMappingURL=typed-header-content.js.map