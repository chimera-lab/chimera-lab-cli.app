/**
 * Config Resolver
 *
 * Resolves effective configuration with explicit precedence:
 * organization defaults -> repository settings -> CLI flags.
 */

import { existsSync } from "node:fs";
import { join } from "node:path";
import { z } from "zod";
import type { RepoMetadata, RepoSettings } from "@chimera-lab/core";
import { SettingsService } from "./settings-service.js";
import { getPathResolver } from "./path-resolver.js";
import { readValidatedJsonFile } from "./json-io.js";

const ORG_CONFIG_SCHEMA = z
  .object({
    name: z.string().optional(),
    version: z.string().optional(),
    defaultTemplate: z.string().optional(),
    template: z.string().optional(),
    rules: z.record(z.unknown()).optional(),
    templates: z.array(z.string()).optional(),
  })
  .passthrough();

export type ConfigSource = "default" | "org" | "repo" | "cli";

export interface ConfigTrace {
  template: ConfigSource;
  validation: ConfigSource;
  validationRuleConfig: ConfigSource;
  validationDisabledRules: ConfigSource;
  metadata: ConfigSource;
}

export interface EffectiveConfig {
  template?: string;
  validation?: RepoSettings["validation"];
  metadata?: RepoMetadata;
}

export interface ResolveConfigOptions {
  template?: string;
}

export interface ResolvedConfig {
  repoPath: string | null;
  orgPath: string | null;
  orgConfig: Record<string, unknown> | null;
  repoSettings: RepoSettings | null;
  repoMetadata: RepoMetadata | null;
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
    const repoMetadata = settings?.loadMetadata() ?? null;

    const orgTemplate = this.readOrgTemplate(orgConfig);
    const orgValidation = this.readOrgValidation(orgConfig);
    const repoValidation = repoSettings?.validation;

    const effectiveTemplate =
      options.template ?? repoSettings?.template ?? orgTemplate;
    const effectiveValidation = this.mergeValidation(orgValidation, repoValidation);
    const effectiveMetadata = repoMetadata ?? undefined;

    const trace: ConfigTrace = {
      template: options.template
        ? "cli"
        : repoSettings?.template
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
      metadata: repoMetadata ? "repo" : "default",
    };

    return {
      repoPath,
      orgPath,
      orgConfig,
      repoSettings,
      repoMetadata,
      effective: {
        ...(effectiveTemplate ? { template: effectiveTemplate } : {}),
        ...(effectiveValidation ? { validation: effectiveValidation } : {}),
        ...(effectiveMetadata ? { metadata: effectiveMetadata } : {}),
      },
      trace,
    };
  }

  private loadOrgConfig(orgPath: string | null): Record<string, unknown> | null {
    if (!orgPath) {
      return null;
    }

    const orgConfigPath = join(orgPath, ".chimera-lab", "org.json");
    if (!existsSync(orgConfigPath)) {
      return null;
    }

    const parsed = readValidatedJsonFile(orgConfigPath, ORG_CONFIG_SCHEMA);
    return parsed.data ?? null;
  }

  private readOrgTemplate(orgConfig: Record<string, unknown> | null): string | undefined {
    if (!orgConfig) {
      return undefined;
    }

    const defaultTemplate = orgConfig["defaultTemplate"];
    if (typeof defaultTemplate === "string" && defaultTemplate.length > 0) {
      return defaultTemplate;
    }

    const template = orgConfig["template"];
    if (typeof template === "string" && template.length > 0) {
      return template;
    }

    return undefined;
  }

  private readOrgValidation(
    orgConfig: Record<string, unknown> | null
  ): RepoSettings["validation"] | undefined {
    if (!orgConfig) {
      return undefined;
    }

    const rules = orgConfig["rules"];
    if (!rules || typeof rules !== "object" || Array.isArray(rules)) {
      return undefined;
    }

    const ruleObject = rules as Record<string, unknown>;
    const explicitRuleConfig = ruleObject["ruleConfig"];
    const explicitDisabledRules = ruleObject["disabledRules"];

    const ruleConfig =
      explicitRuleConfig &&
      typeof explicitRuleConfig === "object" &&
      !Array.isArray(explicitRuleConfig)
        ? (explicitRuleConfig as Record<string, unknown>)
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