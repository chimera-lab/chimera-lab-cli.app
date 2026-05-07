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

export class CmrDirectiveResolver {
  /**
   * Resolve a single CMR directive to markdown content
   */
  async resolve(directive: CmrDirective): Promise<CmrResolveResult> {
    const { group, subcommand, params } = directive.parsed;

    // Validate parsed directive structure
    if (!group || !subcommand) {
      return {
        success: false,
        error: `CMR directive malformed: group or subcommand is empty`,
      };
    }

    const entry = defaultRegistry.resolve(directive);
    if (!entry) {
      return {
        success: false,
        error: `CMR command not found: ${group}.${subcommand}. Check that the command is registered.`,
      };
    }

    try {
      const result = await entry.handler(params);
      // Ensure result conforms to CmrResolveResult
      if (!result.success && !result.error) {
        result.error = "Handler failed without error message";
      }
      return result;
    } catch (error) {
      return {
        success: false,
        error: `CMR handler error: ${error instanceof Error ? error.message : String(error)}`,
      };
    }
  }
}
