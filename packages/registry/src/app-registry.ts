// packages/registry/src/app-registry.ts

import {
  getTypeDefinition,
  _registerCustomRepoType,
  _registerPolicyOverride,
} from "@chimera-lab/core";
import type { RepoTypeDefinition, RepoTypePolicy } from "@chimera-lab/core";
import { register } from "@chimera-lab/rules";
import type { DocumentRuleClass } from "@chimera-lab/rules";
import { defaultRegistry, defaultDataProviderRegistry } from "@chimera-lab/services";
import type { RegisteredDirective } from "@chimera-lab/services";
import type { DataProvider } from "@chimera-lab/services";
import type { PartialRepoTypeDefinition, RepoTypeOverride } from "./types.js";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/**
 * Convert a PartialRepoTypeDefinition into a full RepoTypeDefinition by
 * filling in sensible defaults for every omitted field.
 */
function toFullDefinition(def: PartialRepoTypeDefinition): RepoTypeDefinition {
  const parentTemplates = def.parentTemplates ?? ["repository.template"];
  return {
    suffix: def.suffix,
    description: def.description ?? def.suffix.slice(1),
    defaultTemplate: parentTemplates[0] ?? "repository.template",
    parentTemplates,
    capabilities: def.capabilities ?? [],
    requiredDirectives: def.requiredDirectives ?? [],
    recommendedDirectives: def.recommendedDirectives ?? [],
    headerSections: def.headerSections ?? [],
    policy: def.policy ?? {},
  };
}

// ---------------------------------------------------------------------------
// AppRegistry
// ---------------------------------------------------------------------------

export class AppRegistry {
  // --- Rule registration (delegates to @chimera-lab/rules registry) ---

  /**
   * Register a custom validation rule.
   * If a rule with the same name is already registered, it will be replaced.
   * This is how you override built-in rules.
   */
  registerRule(RuleClass: DocumentRuleClass): this {
    register(RuleClass);
    return this;
  }

  // --- Repo type management ---

  /**
   * Register a new repo type with sensible defaults for any omitted field.
   * Throws if a type with the same suffix already exists — use overrideRepoType() instead.
   */
  defineRepoType(def: PartialRepoTypeDefinition): this {
    const existing = getTypeDefinition(def.suffix);
    if (existing) {
      throw new Error(
        `Cannot define "${def.suffix}" — suffix already exists. Use overrideRepoType() or replaceRepoType() instead.`,
      );
    }
    _registerCustomRepoType(toFullDefinition(def));
    return this;
  }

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
  overrideRepoType(override: RepoTypeOverride): this {
    const existing = getTypeDefinition(override.suffix);
    if (!existing) {
      throw new Error(
        `Cannot override "${override.suffix}" — suffix not found. Use defineRepoType() to register a new type.`,
      );
    }

    // Apply policy override to core module (affects resolveRepoTypePolicy)
    if (override.policy) {
      _registerPolicyOverride(override.suffix, override.policy);
    }

    // Merge non-policy fields into a new custom type definition
    const merged: RepoTypeDefinition = {
      suffix: existing.suffix,
      description: override.description ?? existing.description,
      defaultTemplate: existing.defaultTemplate,
      parentTemplates: override.parentTemplates ?? existing.parentTemplates,
      capabilities: override.capabilities ?? existing.capabilities,
      requiredDirectives: override.requiredDirectives ?? existing.requiredDirectives,
      recommendedDirectives: override.recommendedDirectives ?? existing.recommendedDirectives,
      headerSections: override.headerSections ?? existing.headerSections,
      // Policy in the definition stays as base; resolved policy uses _userPolicyOverrides
      policy: existing.policy,
    };

    _registerCustomRepoType(merged);
    return this;
  }

  /**
   * Fully replace an existing repo type definition.
   * Use this when you want complete control with no merge.
   */
  replaceRepoType(def: PartialRepoTypeDefinition): this {
    _registerCustomRepoType(toFullDefinition(def));
    return this;
  }

  /**
   * Shorthand for overriding only the policy of an existing type.
   * The most common use case for users.
   *
   * @example
   * registry.overrideTypePolicy(".template", { disabledRules: ["header-emoji"] })
   */
  overrideTypePolicy(suffix: string, policy: Partial<RepoTypePolicy>): this {
    return this.overrideRepoType({ suffix, policy });
  }

  // --- CMR handler registration (delegates to services defaultRegistry) ---

  registerDirectiveHandler(entry: RegisteredDirective): this {
    defaultRegistry.register(entry);
    return this;
  }

  // --- DataProvider registration (delegates to services DataProviderRegistry) ---

  registerDataProvider(provider: DataProvider): this {
    defaultDataProviderRegistry.register(provider);
    return this;
  }

  // --- Command queue (CLI picks up before program.parse()) ---

  private _pendingCommands: unknown[] = [];

  registerCommand(cmd: unknown): this {
    this._pendingCommands.push(cmd);
    return this;
  }

  getPendingCommands(): unknown[] {
    return [...this._pendingCommands];
  }
}

export const registry = new AppRegistry();
