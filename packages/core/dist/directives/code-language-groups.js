/**
 * Language group constants for the <code> directive variable injection system.
 *
 * Languages are grouped by how they declare variables, not by individual language name.
 * This allows reuse of var-declaration logic across similar languages.
 */
/** Languages that use UPPER_CASE=value shell-style variable declarations */
export const LanguageVariables = new Set([
    "bash", "sh", "zsh", "shell", "fish",
]);
/**
 * Languages that use `const NAME = "value"` declarations (JS/TS style).
 * Covers all C-family and similar languages that use assignment with `const`/`let`/`var`.
 */
export const CamelCaseLanguageVariables = new Set([
    "js", "javascript", "ts", "typescript", "node",
    "java", "kotlin", "swift", "c", "cpp", "c++", "c#", "csharp",
    "rust", "go", "ruby", "perl",
]);
/** Languages that use NAME = "value" assignment-style declarations (Python/R style) */
export const AssignmentLanguageVariables = new Set([
    "python", "py", "r",
]);
/** Markup and config languages — no variable declarations, injection is skipped */
export const MarkupLanguage = new Set([
    "html", "xml", "markdown", "md", "yaml", "yml", "json", "toml", "ini", "css", "scss", "sass",
]);
/**
 * Generate the variable declaration line for a given language and variable name/value.
 *
 * Returns `null` for markup/config languages where injection is not applicable.
 * Falls back to shell-style for unknown languages.
 *
 * @param lang   - The fenced code block language identifier (e.g. "bash", "js")
 * @param name   - The variable name (e.g. "REPO_SRC")
 * @param value  - The resolved value string
 * @returns The declaration line string, or `null` if injection should be skipped
 */
export function getVarDeclaration(lang, name, value) {
    const l = lang.toLowerCase();
    if (MarkupLanguage.has(l)) {
        return null;
    }
    if (LanguageVariables.has(l)) {
        return `${name}=${value}`;
    }
    if (CamelCaseLanguageVariables.has(l)) {
        return `const ${name} = "${value}"`;
    }
    if (AssignmentLanguageVariables.has(l)) {
        return `${name} = "${value}"`;
    }
    // Fallback: shell-style for unknown languages
    return `${name}=${value}`;
}
/**
 * Determine if a given code block body already contains a declaration for `name`.
 * Checks common declaration patterns across all language groups.
 *
 * @param codeBody - The raw code block content (lines between fences)
 * @param name     - The variable name to check for
 * @returns `true` if a declaration already exists
 */
export function hasVarDeclaration(codeBody, name) {
    const lines = codeBody.split("\n");
    return lines.some((line) => {
        const trimmed = line.trimStart();
        return (
        // Shell-style: NAME=... or NAME =...
        trimmed.startsWith(`${name}=`) ||
            trimmed.startsWith(`${name} =`) ||
            // JS/TS: const NAME = ... or let NAME = ... or var NAME = ...
            /^(?:const|let|var)\s+NAME\s*=/.test(trimmed.replace("NAME", name)) ||
            // Explicit match for the name followed by assignment
            new RegExp(`^(?:const|let|var)\\s+${name}\\s*=`).test(trimmed));
    });
}
//# sourceMappingURL=code-language-groups.js.map