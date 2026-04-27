/**
 * Config Resolver
 *
 * Resolves effective configuration with explicit precedence:
 * organization defaults -> repository settings -> CLI flags.
 */

import { existsSync } from "node:fs";
import { join } from "node:path";
import { z } from "zod";
import type { RepoSettings } from "@chimera-lab/core";
import { SettingsService } from "./settings-service.js";
import { getPathResolver } from "./path-resolver.js";
import { readValidatedJsonFile } from "./json-io.js";
import { isRecord } from "./type-guards.js";

const ORG_CONFIG_SCHEMA = z
  .object({
    name: z.string().optional(),
    version: z.union([z.string(), z.number()]).optional(),
    template: z.string().optional(),
    rules: z.record(z.unknown()).optional(),
    templates: z.array(z.string()).optional(),
    llm: z.object({
      headerPrompts: z.record(z.string()).optional(),
    }).optional(),
    display: z.object({
      colors: z.record(z.string()).optional(),
    }).optional(),
  })
  .passthrough();

type OrgConfig = z.infer<typeof ORG_CONFIG_SCHEMA>;

export type ConfigSource = "default" | "org" | "repo" | "cli";

export interface ConfigTrace {
  template: ConfigSource;
  validation: ConfigSource;
  validationRuleConfig: ConfigSource;
  validationDisabledRules: ConfigSource;
  llmHeaderPrompts: ConfigSource;
  displayColors: ConfigSource;
}

export interface EffectiveConfig {
  template?: string;
  validation?: RepoSettings["validation"];
  llm?: RepoSettings["llm"];
  display?: RepoSettings["display"];
}

export interface ResolveConfigOptions {
  template?: string;
}

export interface ResolvedConfig {
  repoPath: string | null;
  orgPath: string | null;
  orgConfig: OrgConfig | null;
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

    const orgConfig = this.loadOrgConfig(orgPath);

    const settings = repoPath ? new SettingsService(repoPath) : null;
    const repoSettings = settings?.loadSettings() ?? null;
    const orgTemplate = this.readOrgTemplate(orgConfig);
    const orgValidation = this.readOrgValidation(orgConfig);
    const repoValidation = repoSettings?.validation;

    const repoTemplate = repoSettings?.template as string | undefined;
    const effectiveTemplate =
      options.template ?? repoTemplate ?? orgTemplate;
    const effectiveValidation = this.mergeValidation(orgValidation, repoValidation);
    const orgLlm = this.readOrgLlm(orgConfig);
    const orgDisplay = this.readOrgDisplay(orgConfig);
    const effectiveLlm = this.mergeLlm(orgLlm, repoSettings?.llm);
    const effectiveDisplay = this.mergeDisplay(orgDisplay, repoSettings?.display);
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
      validationDisabledRules: repoValidation?.disabledRules
        ? "repo"
        : orgValidation?.disabledRules
          ? "org"
          : "default",
      llmHeaderPrompts: repoSettings?.llm?.headerPrompts
        ? "repo"
        : orgLlm?.headerPrompts
          ? "org"
          : "default",
      displayColors: repoSettings?.display?.colors
        ? "repo"
        : orgDisplay?.colors
          ? "org"
          : "default",
    };

    return {
      repoPath,
      orgPath,
      orgConfig,
      repoSettings,
      effective: {
        ...(effectiveTemplate ? { template: effectiveTemplate } : {}),
        ...(effectiveValidation ? { validation: effectiveValidation } : {}),
        ...(effectiveLlm ? { llm: effectiveLlm } : {}),
        ...(effectiveDisplay ? { display: effectiveDisplay } : {}),
      },
      trace,
    };
  }

  private loadOrgConfig(orgPath: string | null): OrgConfig | null {
    if (!orgPath) {
      return null;
    }

    const orgConfigPath = join(orgPath, ".chimera-lab", "settings.json");
    if (!existsSync(orgConfigPath)) {
      return null;
    }

    const parsed = readValidatedJsonFile(orgConfigPath, ORG_CONFIG_SCHEMA);
    return parsed.data ?? null;
  }

  private readOrgTemplate(orgConfig: OrgConfig | null): string | undefined {
    if (!orgConfig) {
      return undefined;
    }

    const template = orgConfig.template;
    if (typeof template === "string" && template.length > 0) {
      return template;
    }

    return undefined;
  }

  private readOrgLlm(
    orgConfig: OrgConfig | null
  ): RepoSettings["llm"] | undefined {
    if (!orgConfig?.llm?.headerPrompts) {
      return undefined;
    }
    return { headerPrompts: orgConfig.llm.headerPrompts };
  }

  private readOrgDisplay(
    orgConfig: OrgConfig | null
  ): RepoSettings["display"] | undefined {
    if (!orgConfig?.display?.colors) {
      return undefined;
    }
    return { colors: orgConfig.display.colors };
  }

  private readOrgValidation(
    orgConfig: OrgConfig | null
  ): RepoSettings["validation"] | undefined {
    if (!orgConfig) {
      return undefined;
    }

    const rules = orgConfig.rules;
    if (!isRecord(rules)) {
      return undefined;
    }

    const ruleObject = rules;
    const explicitRuleConfig = ruleObject["ruleConfig"];
    const explicitDisabledRules = ruleObject["disabledRules"];

    const ruleConfig =
      isRecord(explicitRuleConfig)
        ? explicitRuleConfig
        : this.omitKeys(ruleObject, ["disabledRules", "ruleConfig"]);

    const disabledRules = Array.isArray(explicitDisabledRules)
      ? explicitDisabledRules.filter((v): v is string => typeof v === "string")
      : [];

    return this.buildValidation(ruleConfig, disabledRules);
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

    return this.buildValidation(
      mergedRuleConfig,
      [...new Set(mergedDisabledRules)]
    );
  }

  private mergeLlm(
    orgLlm: RepoSettings["llm"] | undefined,
    repoLlm: RepoSettings["llm"] | undefined
  ): RepoSettings["llm"] | undefined {
    const merged = {
      ...(orgLlm?.headerPrompts ?? {}),
      ...(repoLlm?.headerPrompts ?? {}),
    };
    if (Object.keys(merged).length === 0) {
      return undefined;
    }
    return { headerPrompts: merged };
  }

  private mergeDisplay(
    orgDisplay: RepoSettings["display"] | undefined,
    repoDisplay: RepoSettings["display"] | undefined
  ): RepoSettings["display"] | undefined {
    const merged = {
      ...(orgDisplay?.colors ?? {}),
      ...(repoDisplay?.colors ?? {}),
    };
    if (Object.keys(merged).length === 0) {
      return undefined;
    }
    return { colors: merged };
  }

  private buildValidation(
    ruleConfig: Record<string, unknown>,
    disabledRules: string[]
  ): RepoSettings["validation"] | undefined {
    const validation: NonNullable<RepoSettings["validation"]> = {};

    if (Object.keys(ruleConfig).length > 0) {
      validation.ruleConfig = ruleConfig;
    }

    if (disabledRules.length > 0) {
      validation.disabledRules = disabledRules;
    }

    return Object.keys(validation).length > 0 ? validation : undefined;
  }

  private omitKeys(
    obj: Record<string, unknown>,
    keys: string[]
  ): Record<string, unknown> {
    const result: Record<string, unknown> = {};
    for (const [key, value] of Object.entries(obj)) {
      if (!keys.includes(key)) {
        result[key] = value;
      }
    }
    return result;
  }
}

/**
 * Create config resolver instance.
 */
export function getConfigResolver(): ConfigResolver {
  return new ConfigResolver();
}
