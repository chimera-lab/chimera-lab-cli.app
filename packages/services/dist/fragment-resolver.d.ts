/**
 * Fragment Resolver Service
 *
 * Resolves fragment directives to actual content.
 * Supports local files and remote GitHub files.
 */
import { type FragmentDirective } from "@chimera-lab/core";
/**
 * Result of resolving a fragment directive
 */
export interface FragmentResolveResult {
    /** Whether resolution was successful */
    success: boolean;
    /** Resolved content (if successful) */
    content?: string;
    /** Error message (if failed) */
    error?: string;
    /** The directive that was resolved */
    directive: FragmentDirective;
    /** Source type */
    source: "local" | "github" | "submodule" | "cache" | "invalid";
}
/**
 * Fragment Resolver
 *
 * Resolves fragment directives by loading content from local or remote files.
 * Supports anchor extraction for partial content inclusion.
 */
export declare class FragmentResolver {
    private readonly repoRoot;
    private readonly cache;
    private readonly parser;
    private readonly githubToken?;
    private readonly gitClient;
    constructor(repoRoot: string, options?: {
        githubToken?: string;
    });
    /**
     * Resolve a fragment directive to its content
     */
    resolve(directive: FragmentDirective): Promise<FragmentResolveResult>;
    /**
     * Resolve multiple directives
     */
    resolveAll(directives: FragmentDirective[]): Promise<FragmentResolveResult[]>;
    /**
     * Clear the cache
     */
    clearCache(): void;
    /**
     * Resolve a local file path
     */
    private resolveLocal;
    /**
     * Resolve a file from a git submodule
     */
    private resolveSubmodule;
    private escapeRegExp;
    /**
     * Resolve a GitHub file
     */
    private resolveGitHub;
    /**
     * Extract a section from markdown content based on anchor
     * Returns content from the anchor header to the next header of same or higher level
     */
    private extractSection;
    /**
     * Extract section content between headers
     */
    private extractSectionContent;
}
/**
 * Create Fragment resolver for a repository
 */
export declare function createFragmentResolver(repoRoot: string, options?: {
    githubToken?: string;
}): FragmentResolver;
//# sourceMappingURL=fragment-resolver.d.ts.map