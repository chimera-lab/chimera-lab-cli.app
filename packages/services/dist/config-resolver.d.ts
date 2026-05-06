/**
 * Config Resolver
 *
 * Resolves effective configuration with explicit precedence:
 * organization defaults -> repository settings -> CLI flags.
 */
import { type RepoSettings, type OrgSettings, type VarDefinition } from "@chimera-lab/core";
export type ConfigSource = "default" | "org" | "repo" | "cli";
export interface ConfigTrace {
    template: ConfigSource;
    validation: ConfigSource;
    validationRuleConfig: ConfigSource;
    validationDisabledRules: ConfigSource;
    llmHeaderPrompts: ConfigSource;
    displayColors: ConfigSource;
    vars: ConfigSource;
}
export interface EffectiveConfig {
    template?: string;
    validation?: RepoSettings["validation"];
    llm?: RepoSettings["llm"];
    display?: RepoSettings["display"];
    vars?: VarDefinition[];
}
export interface ResolveConfigOptions {
    template?: string;
}
export interface ResolvedConfig {
    repoPath: string | null;
    orgPath: string | null;
    orgSettings: OrgSettings | null;
    repoSettings: RepoSettings | null;
    effective: EffectiveConfig;
    trace: ConfigTrace;
}
/**
 * ConfigResolver service
 */
export declare class ConfigResolver {
    /**
     * Resolve effective configuration using explicit precedence.
     */
    resolve(options?: ResolveConfigOptions): Promise<ResolvedConfig>;
    private loadOrgSettings;
    private mergeValidation;
    private mergeLlm;
    private mergeDisplay;
    private mergeVars;
}
/**
 * Create config resolver instance.
 */
export declare function getConfigResolver(): ConfigResolver;
//# sourceMappingURL=config-resolver.d.ts.map