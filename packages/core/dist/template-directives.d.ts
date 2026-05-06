/**
 * Template Directives Parser
 *
 * Parse and render paired HTML-like directives embedded in markdown comments.
 *
 * Syntax (all directives are paired):
 *   Pending:  <!-- <type attr="value"> --><!-- </type> -->
 *   Applied:  <!-- <type attr="value" applied> -->body<!-- </type> -->
 *
 * Directive types:
 *   var      – inline value substitution:  <!-- <var key="org.name"> --><!-- </var> -->
 *   llm      – AI-generated content:       <!-- <llm prompt="Overview"> --><!-- </llm> -->
 *   fragment – include external content:   <!-- <fragment src="submodule@x/y" mode="content"> --><!-- </fragment> -->
 *   i18n     – localised string:           <!-- <i18n ref="pt.global.intro"> --><!-- </i18n> -->
 *   cmr      – embedded CLI output:        <!-- <cmr cmd="org.stats"> --><!-- </cmr> -->
 *   toc      – auto-generated TOC:         <!-- <toc> --><!-- </toc> -->
 */
export type FragmentSelectionMode = "section" | "content" | "header";
/** All recognized directive type names */
export type DirectiveTypeName = "var" | "llm" | "fragment" | "i18n" | "cmr" | "toc" | "badges";
/** Returns true for block-level directives whose body is wrapped with surrounding newlines */
export declare function isBlockDirective(type: DirectiveTypeName): boolean;
/**
 * Fragment directive for including external content.
 * Format: <!-- <fragment src="url" mode="section"> --><!-- </fragment> -->
 */
export interface FragmentDirective {
    type: "fragment";
    /** Source URL or path */
    source: string;
    /** Parsed URL components */
    parsed: {
        provider: "github" | "gitlab" | "bitbucket" | "local" | "submodule" | "invalid";
        owner?: string;
        repo?: string;
        submodule?: string;
        ref?: string;
        path: string;
        fragment?: string;
        mode?: FragmentSelectionMode;
        parseError?: string;
    };
    /** Whether this directive has been applied */
    applied: boolean;
    /** Line number of the opening tag */
    line: number;
    /** Full opening tag text */
    rawOpen: string;
    /** Full closing tag text */
    rawClose: string;
    /** Resolved content (empty when pending) */
    innerContent: string;
}
/**
 * AI/LLM directive for generated content.
 * Format: <!-- <llm prompt="Overview"> --><!-- </llm> -->
 */
export interface LLMDirective {
    type: "llm";
    /** Prompt text */
    prompt: string;
    /** Whether this directive has been applied */
    applied: boolean;
    /** Line number of the opening tag */
    line: number;
    /** Full opening tag text */
    rawOpen: string;
    /** Full closing tag text */
    rawClose: string;
    /** Generated content (empty when pending) */
    innerContent: string;
}
/**
 * Internationalization directive for localized content.
 * Format: <!-- <i18n ref="pt.global.introduction"> --><!-- </i18n> -->
 * Resolves to: docs/lang/{locale}/{file}.json -> {key.subkey}
 */
export interface I18nDirective {
    type: "i18n";
    /** Full reference string (e.g., "pt.global.introduction") */
    reference: string;
    /** Parsed reference components */
    parsed: {
        /** Locale code (e.g., "pt", "en", "es") */
        locale: string;
        /** JSON file name without extension (e.g., "global") */
        file: string;
        /** Key path within JSON (e.g., "introduction" or "section.title") */
        key: string;
    };
    /** Resolved file path (e.g., "docs/lang/pt/global.json") */
    filePath: string;
    /** Whether this directive has been applied */
    applied: boolean;
    /** Line number of the opening tag */
    line: number;
    /** Full opening tag text */
    rawOpen: string;
    /** Full closing tag text */
    rawClose: string;
    /** Resolved string value (empty when pending) */
    innerContent: string;
}
/**
 * CMR CLI directive for embedding CLI command output.
 * Format: <!-- <cmr cmd="org.stats"> --><!-- </cmr> -->
 * With params: <!-- <cmr cmd="org.list[suffix=app]"> --><!-- </cmr> -->
 */
export interface CmrDirective {
    type: "cmr";
    /** Full command string (e.g., "org.stats", "org.list[suffix=app]") */
    command: string;
    /** Parsed command parts */
    parsed: {
        /** Command group (e.g., "org", "project") */
        group: string;
        /** Subcommand (e.g., "list", "stats") */
        subcommand: string;
        /** Optional parameters */
        params: Record<string, string>;
    };
    /** Whether content has already been generated */
    applied: boolean;
    /** Line number of the opening tag */
    line: number;
    /** Full opening tag text */
    rawOpen: string;
    /** Full closing tag text */
    rawClose: string;
    /** Generated content (empty when pending) */
    innerContent: string;
}
/**
 * TOC directive for auto-generated table of contents.
 * Format: <!-- <toc> --><!-- </toc> -->
 */
export interface TocDirective {
    type: "toc";
    /** Whether content has already been generated */
    applied: boolean;
    /** Line number of the opening tag */
    line: number;
    /** Full opening tag text */
    rawOpen: string;
    /** Full closing tag text */
    rawClose: string;
    /** Generated TOC content (empty when pending) */
    innerContent: string;
}
/**
 * Badges directive for rendering shields.io badge markdown.
 * Format: <!-- <badges provider="shields.io" name="my-badge"> --><!-- </badges> -->
 * Applied: <!-- <badges provider="shields.io" name="my-badge" applied> -->[![...](...)](#)<!-- </badges> -->
 *
 * The `name` attribute references a badge defined in .chimera-lab/config.json badges[].
 * Multiple badges can be referenced using a comma-separated list in `name`.
 *
 * Any extra attributes beyond `provider`, `name`, and `applied` are collected as `overrides`
 * and applied on top of the per-badge config values. Supported override keys:
 *   style — shields.io style (flat, flat-square, plastic, for-the-badge, social)
 *   color — badge color (hex without # or named color)
 *   label — left-side label text
 * Example: <!-- <badges name="license,stars" style="for-the-badge"> --><!-- </badges> -->
 */
export interface BadgesDirective {
    type: "badges";
    /** Badge provider (e.g. "shields.io") */
    provider: string;
    /**
     * Comma-separated badge name(s) referencing config.badges[].name.
     * E.g. name="version" or name="version,license,build"
     */
    name: string;
    /**
     * Directive-level overrides applied on top of per-badge config values.
     * Keys map directly to BadgeDefinition fields (e.g. style, color, label).
     */
    overrides: Record<string, string>;
    /**
     * Rendering layout for the badge group.
     * - "block": one badge per line (default)
     * - "inline": all badges on a single line separated by spaces
     */
    layout: "block" | "inline";
    /** Whether this directive has been applied */
    applied: boolean;
    /** Line number of the opening tag */
    line: number;
    /** Full opening tag text */
    rawOpen: string;
    /** Full closing tag text */
    rawClose: string;
    /** Rendered badge markdown (empty when pending) */
    innerContent: string;
}
/**
 * Template variable directive for inline value substitution.
 * Format: <!-- <var key="org.name"> --><!-- </var> -->
 * Applied: <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> -->
 *
 * Recognised keys (resolved by the CLI render pipeline):
 *   "org.name"          – organisation name (from settings/meta or path).
 *   "repo.name"         – repository name (from metadata.repo.name or path).
 *   "repo.type"         – repository type (from metadata.repo.type).
 *   "repo.remote"       – git origin URL.
 *   "repo.owner"        – GitHub owner parsed from repo.remote.
 *   "repo.url"          – canonical https://github.com/OWNER/REPO URL.
 *   "repo.description"  – repository description (from metadata.description).
 *   "repo.tagline"      – first 3 metadata.tags joined with " · ".
 *   "var.<key>"         – passthrough from settings.vars.
 */
export interface VarDirective {
    type: "var";
    /** Variable key (e.g., "repo.name", "org.name") */
    key: string;
    /** Whether this directive has been applied */
    applied: boolean;
    /** Line number of the opening tag */
    line: number;
    /** Full opening tag text */
    rawOpen: string;
    /** Full closing tag text */
    rawClose: string;
    /** Substituted value (empty when pending) */
    innerContent: string;
}
/** Union of all template directives */
export type TemplateDirective = FragmentDirective | LLMDirective | I18nDirective | CmrDirective | TocDirective | BadgesDirective | VarDirective;
/**
 * Parse all template directives from markdown content.
 * Returns directives in document order.
 */
export declare function parseTemplateDirectives(content: string): TemplateDirective[];
/** Find all fragment directives in content */
export declare function findFragments(content: string): FragmentDirective[];
/** Find all LLM directives in content */
export declare function findLLMDirectives(content: string): LLMDirective[];
/** Find only pending (not yet applied) LLM directives */
export declare function findPendingLLMDirectives(content: string): LLMDirective[];
/** Find all i18n directives in content */
export declare function findI18nDirectives(content: string): I18nDirective[];
/** Find all CMR directives in content */
export declare function findCmrDirectives(content: string): CmrDirective[];
/** Find only pending (not yet applied) CMR directives */
export declare function findPendingCmrDirectives(content: string): CmrDirective[];
/** Find all TOC directives in content */
export declare function findTocDirectives(content: string): TocDirective[];
/** Find only pending (not yet applied) TOC directives */
export declare function findPendingTocDirectives(content: string): TocDirective[];
/** Find all badges directives in content */
export declare function findBadgesDirectives(content: string): BadgesDirective[];
/** Find all pending (unapplied) badges directives in content */
export declare function findPendingBadgesDirectives(content: string): BadgesDirective[];
/** Find all var directives in content */
export declare function findVarDirectives(content: string): VarDirective[];
/** Find only pending (not yet applied) var directives */
export declare function findPendingVarDirectives(content: string): VarDirective[];
/**
 * Returns true when a var directive's open tag sits inside a Markdown URL.
 *
 * A Markdown URL is the content between `(` and `)` in `[text](url)` or
 * `[![alt](img-url)](link-url)`.  HTML comment tags inside a URL break
 * most Markdown renderers, so var directives in that position should have
 * their wrapper stripped (see `replaceDirectiveContent` with `stripWrapper`).
 */
export declare function isVarDirectiveInUrl(content: string, directive: VarDirective): boolean;
/**
 * Replace the inner content of a paired directive in the document.
 *
 * Locates rawOpen and rawClose in content and replaces everything between
 * them with newBody. When markApplied is true, adds the `applied` attribute
 * to the open tag if not already present.
 */
export declare function replaceDirectiveContent(content: string, directive: {
    rawOpen: string;
    rawClose: string;
}, newBody: string, opts?: {
    markApplied?: boolean;
    stripWrapper?: boolean;
}): string;
/** Build a pending var directive */
export declare function buildPendingVarDirective(key: string): string;
/** Build a pending LLM directive */
export declare function buildPendingLLMDirective(prompt: string): string;
/** Build a pending fragment directive */
export declare function buildPendingFragmentDirective(src: string, mode?: FragmentSelectionMode): string;
/** Build a pending i18n directive */
export declare function buildPendingI18nDirective(ref: string): string;
/** Build a pending CMR directive */
export declare function buildPendingCmrDirective(cmd: string): string;
/** Build a pending TOC directive */
export declare function buildPendingTocDirective(): string;
/**
 * Build a complete applied LLM directive block (for tag generation / direct insertion).
 * Wraps body with the applied open tag and close tag.
 */
export declare function buildAppliedLLMBlock(prompt: string, body: string): string;
/**
 * Build a complete applied CMR directive block.
 * Wraps body with the applied open tag and close tag.
 */
export declare function buildAppliedCmrBlock(cmd: string, body: string): string;
/**
 * Build a GitHub raw content URL from a parsed fragment directive.
 */
export declare function buildGitHubRawUrl(parsed: FragmentDirective["parsed"]): string | null;
//# sourceMappingURL=template-directives.d.ts.map