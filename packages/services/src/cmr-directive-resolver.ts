/**
 * CMR Directive Resolver
 *
 * Resolves <!-- cmr:<command> --> directives by dispatching to the
 * DirectiveRegistry and producing markdown output.
 */

import type { CmrDirective } from "@chimera-lab/core";
import { defaultRegistry } from "./directives/index.js";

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
export class CmrDirectiveResolver {
  /**
   * Resolve a single CMR directive to markdown content
   */
  async resolve(directive: CmrDirective): Promise<CmrResolveResult> {
    const { params } = directive.parsed;

    const entry = defaultRegistry.resolve(directive);
    if (!entry) {
      return {
        success: false,
        error: `Unknown cmr command: ${directive.parsed.group}.${directive.parsed.subcommand}`,
      };
    }

    try {
      return await entry.handler(params);
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }
}
