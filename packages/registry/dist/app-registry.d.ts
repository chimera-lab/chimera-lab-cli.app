import type { RepoTypePolicy } from "@chimera-lab/core";
import type { DocumentRuleClass } from "@chimera-lab/rules";
import type { RegisteredDirective } from "@chimera-lab/services";
import type { DataProvider } from "@chimera-lab/services";
import type { PartialRepoTypeDefinition, RepoTypeOverride } from "./types.js";
export declare class AppRegistry {
    /**
     * Register a custom validation rule.
     * If a rule with the same name is already registered, it will be replaced.
     * This is how you override built-in rules.
     */
    registerRule(RuleClass: DocumentRuleClass): this;
    /**
     * Register a new repo type with sensible defaults for any omitted field.
     * Throws if a type with the same suffix already exists — use overrideRepoType() instead.
     */
    defineRepoType(def: PartialRepoTypeDefinition): this;
    /**
     * Override fields of an existing built-in or user-defined repo type.
     *
     * Merge rules:
     * - disabledRules, skipRenderPhases: additive union (no duplicates)
     * - capabilities, requiredDirectives, recommendedDirectives, headerSections, parentTemplates: replaced if provided
     * - isTemplateSource: override wins if defined
     * - description: replaced if provided
     *
     * Throws with a helpful message if suffix is not found.
     */
    overrideRepoType(override: RepoTypeOverride): this;
    /**
     * Fully replace an existing repo type definition.
     * Use this when you want complete control with no merge.
     */
    replaceRepoType(def: PartialRepoTypeDefinition): this;
    /**
     * Shorthand for overriding only the policy of an existing type.
     * The most common use case for users.
     *
     * @example
     * registry.overrideTypePolicy(".template", { disabledRules: ["header-emoji"] })
     */
    overrideTypePolicy(suffix: string, policy: Partial<RepoTypePolicy>): this;
    registerDirectiveHandler(entry: RegisteredDirective): this;
    registerDataProvider(provider: DataProvider): this;
    private _pendingCommands;
    registerCommand(cmd: unknown): this;
    getPendingCommands(): unknown[];
}
export declare const registry: AppRegistry;
//# sourceMappingURL=app-registry.d.ts.map