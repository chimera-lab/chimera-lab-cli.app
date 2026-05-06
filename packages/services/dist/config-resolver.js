/**
 * Config Resolver
 *
 * Resolves effective configuration with explicit precedence:
 * organization defaults -> repository settings -> CLI flags.
 */
import { existsSync } from "node:fs";
import { join } from "node:path";
import { OrgSettingsSchema, } from "@chimera-lab/core";
import { SettingsService } from "./settings-service.js";
import { getPathResolver } from "./path-resolver.js";
import { readValidatedJsonFile } from "./json-io.js";
/**
 * ConfigResolver service
 */
export class ConfigResolver {
    /**
     * Resolve effective configuration using explicit precedence.
     */
    async resolve(options = {}) {
        const pathResolver = getPathResolver();
        const repoPath = await pathResolver.getRepoPath();
        const orgPath = await pathResolver.getOrgPath();
        const orgSettings = this.loadOrgSettings(orgPath);
        const settings = repoPath ? new SettingsService(repoPath) : null;
        const repoSettings = settings?.loadSettings() ?? null;
        const orgTemplate = orgSettings?.template;
        const orgValidation = orgSettings?.validation;
        const repoValidation = repoSettings?.validation;
        const repoTemplate = repoSettings?.template;
        const effectiveTemplate = options.template ?? repoTemplate ?? orgTemplate;
        const effectiveValidation = this.mergeValidation(orgValidation, repoValidation);
        const effectiveLlm = this.mergeLlm(orgSettings?.llm, repoSettings?.llm);
        const effectiveDisplay = this.mergeDisplay(orgSettings?.display, repoSettings?.display);
        const effectiveVars = this.mergeVars(orgSettings?.vars, repoSettings?.vars);
        const trace = {
            template: options.template
                ? "cli"
                : repoTemplate
                    ? "repo"
                    : orgTemplate
                        ? "org"
                        : "default",
            validation: repoSettings?.validation
                ? "repo"
                : orgValidation
                    ? "org"
                    : "default",
            validationRuleConfig: repoValidation?.ruleConfig
                ? "repo"
                : orgValidation?.ruleConfig
                    ? "org"
                    : "default",
            validationDisabledRules: repoValidation?.disabledRules?.length
                ? "repo"
                : orgValidation?.disabledRules?.length
                    ? "org"
                    : "default",
            llmHeaderPrompts: repoSettings?.llm?.headerPrompts
                ? "repo"
                : orgSettings?.llm?.headerPrompts
                    ? "org"
                    : "default",
            displayColors: repoSettings?.display?.colors
                ? "repo"
                : orgSettings?.display?.colors
                    ? "org"
                    : "default",
            vars: repoSettings?.vars?.length
                ? "repo"
                : orgSettings?.vars?.length
                    ? "org"
                    : "default",
        };
        return {
            repoPath,
            orgPath,
            orgSettings,
            repoSettings,
            effective: {
                ...(effectiveTemplate ? { template: effectiveTemplate } : {}),
                ...(effectiveValidation ? { validation: effectiveValidation } : {}),
                ...(effectiveLlm ? { llm: effectiveLlm } : {}),
                ...(effectiveDisplay ? { display: effectiveDisplay } : {}),
                ...(effectiveVars ? { vars: effectiveVars } : {}),
            },
            trace,
        };
    }
    loadOrgSettings(orgPath) {
        if (!orgPath)
            return null;
        const configPath = join(orgPath, ".chimera-lab", "config.json");
        if (existsSync(configPath)) {
            const parsed = readValidatedJsonFile(configPath, OrgSettingsSchema);
            return parsed.data ?? null;
        }
        return null;
    }
    mergeValidation(orgValidation, repoValidation) {
        const mergedRuleConfig = {
            ...(orgValidation?.ruleConfig ?? {}),
            ...(repoValidation?.ruleConfig ?? {}),
        };
        const mergedDisabledRules = [
            ...(orgValidation?.disabledRules ?? []),
            ...(repoValidation?.disabledRules ?? []),
        ];
        const validation = {};
        if (Object.keys(mergedRuleConfig).length > 0)
            validation.ruleConfig = mergedRuleConfig;
        if (mergedDisabledRules.length > 0)
            validation.disabledRules = [...new Set(mergedDisabledRules)];
        return Object.keys(validation).length > 0 ? validation : undefined;
    }
    mergeLlm(orgLlm, repoLlm) {
        const merged = { ...(orgLlm?.headerPrompts ?? {}), ...(repoLlm?.headerPrompts ?? {}) };
        return Object.keys(merged).length > 0 ? { headerPrompts: merged } : undefined;
    }
    mergeDisplay(orgDisplay, repoDisplay) {
        const merged = { ...(orgDisplay?.colors ?? {}), ...(repoDisplay?.colors ?? {}) };
        return Object.keys(merged).length > 0 ? { colors: merged } : undefined;
    }
    mergeVars(orgVars, repoVars) {
        if (!orgVars?.length && !repoVars?.length)
            return undefined;
        const map = new Map();
        for (const v of (orgVars ?? []))
            map.set(v.key, v);
        for (const v of (repoVars ?? []))
            map.set(v.key, v);
        return [...map.values()];
    }
}
/**
 * Create config resolver instance.
 */
export function getConfigResolver() {
    return new ConfigResolver();
}
//# sourceMappingURL=config-resolver.js.map