/**
 * DataProvider — unified data-fetching abstraction for layout directives.
 *
 * A `DataProvider` resolves a `<data>` node (which wraps a data-producing
 * child directive such as `<cmr>`) into a plain JavaScript value — always a
 * `Record<string, unknown>` or an `unknown[]` that binding expressions can
 * then traverse.
 *
 * Architecture:
 *   DataProviderRegistry (singleton)
 *     └── CmrDataProvider   (handles <cmr> children)
 *
 * Phase 2 will add `FragmentDataProvider` and `VarDataProvider`.
 */

import type { DataNode, LayoutCmrNode } from "@chimera-lab/core";
import { defaultRegistry } from "../directives/index.js";

// ─── Types ────────────────────────────────────────────────────────────────────

/**
 * Context passed to every provider resolve call.
 * Extended in later phases with per-invocation caching and options.
 */
export interface RenderContext {
  /** Absolute path to the repository being rendered */
  cwd: string;
  /** In-flight result cache — keyed by a provider-specific cache key */
  cache: Map<string, unknown>;
}

/**
 * A DataProvider resolves a `<data>` child directive into a structured value
 * that the scope binder can expose to binding expressions.
 */
export interface DataProvider {
  /**
   * Unique identifier for this provider (matches the child directive type,
   * e.g. `"cmr"`).
   */
  readonly id: string;

  /**
   * Resolve the child directive's payload.
   *
   * @param node    The `<data>` AST node (carries the `name` attribute).
   * @param ctx     Shared render context (includes per-invocation cache).
   * @returns       The structured value (object or array) stored in scope.
   * @throws        On unrecoverable errors; soft errors return `{}`.
   */
  resolve(node: DataNode, ctx: RenderContext): Promise<unknown>;
}

// ─── Registry ─────────────────────────────────────────────────────────────────

export class DataProviderRegistry {
  private readonly providers = new Map<string, DataProvider>();

  register(provider: DataProvider): void {
    this.providers.set(provider.id, provider);
  }

  /**
   * Find the provider that handles the given `<data>` node's child type.
   */
  find(childType: string): DataProvider | undefined {
    return this.providers.get(childType);
  }

  /**
   * Resolve a `<data>` node using the appropriate registered provider.
   * Returns `{}` (empty object) when no provider matches or on soft errors.
   */
  async resolve(node: DataNode, ctx: RenderContext): Promise<unknown> {
    const provider = this.find(node.child.type);
    if (!provider) return {};
    try {
      return await provider.resolve(node, ctx);
    } catch {
      return {};
    }
  }
}

/** Singleton registry — providers register themselves at module load time */
export const defaultDataProviderRegistry = new DataProviderRegistry();

// ─── CmrDataProvider ──────────────────────────────────────────────────────────

/**
 * Resolves `<data>` nodes whose child is a `<cmr>` directive.
 *
 * Delegates to the CMR handler registry, forcing `output=json`.  If the
 * handler returns a JSON string it is parsed; if it already returns a
 * structured object (Phase 2 handler upgrade) it is used directly.
 *
 * Cache key: `cmr:<cmd-string>` within the current `RenderContext`.
 */
export class CmrDataProvider implements DataProvider {
  readonly id = "cmr";

  async resolve(node: DataNode, ctx: RenderContext): Promise<unknown> {
    const cmrNode = node.child as LayoutCmrNode;

    // Build the cache key from the full command string
    const cacheKey = `cmr:${cmrNode.command}`;
    if (ctx.cache.has(cacheKey)) {
      return ctx.cache.get(cacheKey);
    }

    // Force output=json in params
    const params: Record<string, string> = {
      ...cmrNode.parsed.params,
      output: "json",
    };

    // Build a synthetic CmrDirective compatible with the existing registry
    const syntheticDirective = {
      type: "cmr" as const,
      command: cmrNode.command,
      parsed: {
        group: cmrNode.parsed.group,
        subcommand: cmrNode.parsed.subcommand,
        params,
      },
      applied: cmrNode.applied,
      line: 0,
      rawOpen: cmrNode.rawOpen,
      rawClose: cmrNode.rawClose,
      innerContent: cmrNode.innerContent,
    };

    const entry = defaultRegistry.resolve(syntheticDirective);
    if (!entry) {
      throw new Error(
        `CMR command not found: ${cmrNode.parsed.group}.${cmrNode.parsed.subcommand}`
      );
    }

    let resolved: unknown;
    try {
      const handlerResult = await entry.handler(params);
      
      // Check if handler succeeded
      if (!handlerResult.success) {
        throw new Error(
          `CMR handler failed: ${handlerResult.error || "unknown error"}`
        );
      }

      // Check if content is defined
      if (handlerResult.content === undefined) {
        throw new Error(
          `CMR handler returned no content for cmd="${cmrNode.command}"`
        );
      }

      // Parse JSON strictly
      try {
        resolved = JSON.parse(handlerResult.content);
      } catch (jsonError) {
        throw new Error(
          `CMR command did not return valid JSON for cmd="${cmrNode.command}": ` +
          `${jsonError instanceof Error ? jsonError.message : String(jsonError)}`
        );
      }

      // Validate structure: expect either {items: [...]} or [...]
      const isArray = Array.isArray(resolved);
      const isObjectWithItems =
        resolved !== null &&
        typeof resolved === "object" &&
        "items" in resolved &&
        Array.isArray((resolved as Record<string, unknown>).items);

      if (!isArray && !isObjectWithItems) {
        throw new Error(
          `CMR command returned invalid data structure for cmd="${cmrNode.command}". ` +
          `Expected {items: [...]} or [...], got: ${JSON.stringify(resolved).slice(0, 100)}`
        );
      }
    } catch (error) {
      // Re-throw with full context
      throw error;
    }

    ctx.cache.set(cacheKey, resolved);
    return resolved;
  }
}

// Register the default CMR provider
defaultDataProviderRegistry.register(new CmrDataProvider());
