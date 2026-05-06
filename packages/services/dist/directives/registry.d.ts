import type { CmrDirective } from "@chimera-lab/core";
import type { CmrResolveResult } from "../cmr-directive-resolver.js";
export type DirectiveHandler = (params: Record<string, string>) => Promise<CmrResolveResult>;
export interface RegisteredDirective {
    group: string;
    subcommand: string;
    handler: DirectiveHandler;
    /** Optional list of repo-type suffixes this directive is intended for. Used for warnings only — not enforced here. */
    allowedTypes?: string[];
    description?: string;
}
export declare class DirectiveRegistry {
    private readonly handlers;
    register(entry: RegisteredDirective): void;
    resolve(directive: CmrDirective): RegisteredDirective | undefined;
    list(): RegisteredDirective[];
}
export declare const defaultRegistry: DirectiveRegistry;
//# sourceMappingURL=registry.d.ts.map