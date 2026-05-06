/**
 * CMR Directive Resolver
 *
 * Resolves <!-- cmr:<command> --> directives by dispatching to the
 * DirectiveRegistry and producing markdown output.
 */
import { defaultRegistry } from "./directives/index.js";
/**
 * CMR Directive Resolver
 */
export class CmrDirectiveResolver {
    /**
     * Resolve a single CMR directive to markdown content
     */
    async resolve(directive) {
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
        }
        catch (error) {
            return {
                success: false,
                error: error instanceof Error ? error.message : String(error),
            };
        }
    }
}
//# sourceMappingURL=cmr-directive-resolver.js.map