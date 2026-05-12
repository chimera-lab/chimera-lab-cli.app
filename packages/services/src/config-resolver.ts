/**
 * Config Resolver
 *
 * Resolves effective configuration with explicit precedence:
 * organization defaults -> repository settings -> CLI flags.
 */

import { existsSync } from "node:fs";
import { join } from "node:path";
import {
  type RepoSettings,
  type OrgSettings,
  type VarDefinition,
  type BadgeDefinition,
  OrgSettingsSchema,
} from "@chimera-lab/core";
import { SettingsService } from "./settings-service.js";
import { getPathResolver } from "./path-resolver.js";
import { readValidatedJsonFile } from "./json-io.js";

export type ConfigSource = "default" | "org" | "repo" | "cli";

export interface ConfigTrace {
  template: ConfigSource;
  validation: ConfigSource;
  validationRuleConfig: ConfigSource;
  validationDisabledRules: ConfigSource;
  llmHeaderPrompts: ConfigSource;
  displayColors: ConfigSource;
  vars: ConfigSource;
  badges: ConfigSource;
  patterns: ConfigSource;
}

export interface EffectiveConfig {
  template?: string;
  validation?: RepoSettings["validation"];
  llm?: RepoSettings["llm"];
  display?: RepoSettings["display"];
  vars?: VarDefinition[];
  badges?: BadgeDefinition[];
  patterns?: Record<string, string[] | string>;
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
export class ConfigResolver {
  /**
   * Resolve effective configuration using explicit precedence.
   */
  async resolve(options: ResolveConfigOptions = {}): Promise<ResolvedConfig> {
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
    const effectiveBadges = this.mergeBadges(orgSettings?.badges, repoSettings?.badges);
    const effectivePatterns = this.mergePatterns(orgSettings?.patterns, repoSettings?.patterns);
    const trace: ConfigTrace = {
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
      badges: repoSettings?.badges?.length
        ? "repo"
        : orgSettings?.badges?.length
          ? "org"
          : "default",
      patterns: repoSettings?.patterns && Object.keys(repoSettings.patterns).length
        ? "repo"
        : orgSettings?.patterns && Object.keys(orgSettings.patterns).length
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
        ...(effectiveBadges ? { badges: effectiveBadges } : {}),
        ...(effectivePatterns ? { patterns: effectivePatterns } : {}),
      },
      trace,
    };
  }

  private loadOrgSettings(orgPath: string | null): OrgSettings | null {
    if (!orgPath) return null;

    const configPath = join(orgPath, ".chimera-lab", "config.json");
    if (existsSync(configPath)) {
      const parsed = readValidatedJsonFile(configPath, OrgSettingsSchema);
      return parsed.data ?? null;
    }

    return null;
  }

  private mergeValidation(
    orgValidation: RepoSettings["validation"] | undefined,
    repoValidation: RepoSettings["validation"] | undefined
  ): RepoSettings["validation"] | undefined {
    const mergedRuleConfig = {
      ...(orgValidation?.ruleConfig ?? {}),
      ...(repoValidation?.ruleConfig ?? {}),
    };

    const mergedDisabledRules = [
      ...(orgValidation?.disabledRules ?? []),
      ...(repoValidation?.disabledRules ?? []),
    ];

    const validation: NonNullable<RepoSettings["validation"]> = {};
    if (Object.keys(mergedRuleConfig).length > 0) validation.ruleConfig = mergedRuleConfig;
    if (mergedDisabledRules.length > 0) validation.disabledRules = [...new Set(mergedDisabledRules)];
    return Object.keys(validation).length > 0 ? validation : undefined;
  }

  private mergeLlm(
    orgLlm: RepoSettings["llm"] | undefined,
    repoLlm: RepoSettings["llm"] | undefined
  ): RepoSettings["llm"] | undefined {
    const merged = { ...(orgLlm?.headerPrompts ?? {}), ...(repoLlm?.headerPrompts ?? {}) };
    return Object.keys(merged).length > 0 ? { headerPrompts: merged } : undefined;
  }

  private mergeDisplay(
    orgDisplay: RepoSettings["display"] | undefined,
    repoDisplay: RepoSettings["display"] | undefined
  ): RepoSettings["display"] | undefined {
    const merged = { ...(orgDisplay?.colors ?? {}), ...(repoDisplay?.colors ?? {}) };
    return Object.keys(merged).length > 0 ? { colors: merged } : undefined;
  }

  private mergeVars(
    orgVars: VarDefinition[] | undefined,
    repoVars: VarDefinition[] | undefined
  ): VarDefinition[] | undefined {
    if (!orgVars?.length && !repoVars?.length) return undefined;
    const map = new Map<string, VarDefinition>();
    for (const v of (orgVars ?? [])) map.set(v.key, v);
    for (const v of (repoVars ?? [])) map.set(v.key, v);
    return [...map.values()];
  }

  /**
   * Merge badge definitions by `name`. Repo entries override org entries.
   */
  private mergeBadges(
    orgBadges: BadgeDefinition[] | undefined,
    repoBadges: BadgeDefinition[] | undefined
  ): BadgeDefinition[] | undefined {
    if (!orgBadges?.length && !repoBadges?.length) return undefined;
    const map = new Map<string, BadgeDefinition>();
    for (const b of (orgBadges ?? [])) map.set(b.name, b);
    for (const b of (repoBadges ?? [])) map.set(b.name, b);
    return [...map.values()];
  }

  /**
   * Merge file-pattern groups. Repo keys override org keys (whole group replacement).
   */
  private mergePatterns(
    orgPatterns: Record<string, string[] | string> | undefined,
    repoPatterns: Record<string, string[] | string> | undefined
  ): Record<string, string[] | string> | undefined {
    if (!orgPatterns && !repoPatterns) return undefined;
    const merged: Record<string, string[] | string> = { ...(orgPatterns ?? {}), ...(repoPatterns ?? {}) };
    return Object.keys(merged).length > 0 ? merged : undefined;
  }
}

/**
 * Create config resolver instance.
 */
export function getConfigResolver(): ConfigResolver {
  return new ConfigResolver();
}
