/**
 * CMR Directive Resolver
 *
 * Resolves <!-- cmr:<command> --> directives by dispatching to the
 * DirectiveRegistry and producing markdown output.
 */
import type { CmrDirective } from "@chimera-lab/core";
export interface CmrResolveResult {
    success: boolean;
    content?: string;
    error?: string;
    /**
     * When true, the directive's surrounding H3 section should be omitted
     * entirely from injected output (used by sync-directives for handlers
     * that yield no meaningful data, e.g. an empty pinned-repos list).
     *
     * The render-time fallback (in `cmr docs fix`) is to write an empty body
     * (no placeholder text) and leave the surrounding H3 heading in place.
     */
    omit?: boolean;
}
/**
 * CMR Directive Resolver
 */
export declare class CmrDirectiveResolver {
    /**
     * Resolve a single CMR directive to markdown content
     */
    resolve(directive: CmrDirective): Promise<CmrResolveResult>;
}
//# sourceMappingURL=cmr-directive-resolver.d.ts.map