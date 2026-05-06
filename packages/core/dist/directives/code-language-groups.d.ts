/**
 * Language group constants for the <code> directive variable injection system.
 *
 * Languages are grouped by how they declare variables, not by individual language name.
 * This allows reuse of var-declaration logic across similar languages.
 */
/** Languages that use UPPER_CASE=value shell-style variable declarations */
export declare const LanguageVariables: Set<string>;
/**
 * Languages that use `const NAME = "value"` declarations (JS/TS style).
 * Covers all C-family and similar languages that use assignment with `const`/`let`/`var`.
 */
export declare const CamelCaseLanguageVariables: Set<string>;
/** Languages that use NAME = "value" assignment-style declarations (Python/R style) */
export declare const AssignmentLanguageVariables: Set<string>;
/** Markup and config languages — no variable declarations, injection is skipped */
export declare const MarkupLanguage: Set<string>;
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
export declare function getVarDeclaration(lang: string, name: string, value: string): string | null;
/**
 * Determine if a given code block body already contains a declaration for `name`.
 * Checks common declaration patterns across all language groups.
 *
 * @param codeBody - The raw code block content (lines between fences)
 * @param name     - The variable name to check for
 * @returns `true` if a declaration already exists
 */
export declare function hasVarDeclaration(codeBody: string, name: string): boolean;
//# sourceMappingURL=code-language-groups.d.ts.map