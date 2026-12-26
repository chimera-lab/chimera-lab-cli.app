/**
 * Pure classification resolution, cascade, alias lookup, collision detection,
 * and canonical pivot conversion (`old -> chimera-lab -> new`).
 *
 * No filesystem or git calls are allowed in @chimera-lab/core.
 */

import { BUILTIN_CLASSIFICATION_SCHEMES, getBuiltinScheme } from "./builtins.js";
import type {
  ClassificationCollision,
  ClassificationConfig,
  ClassificationIssue,
  ClassificationNode,
  ClassificationScheme,
  ParsedTopicFolderName,
  TopicVerificationStatus,
} from "./schema.js";

/** A mapping target: one node ID or several (several = 1:N, lossy). */
export type MappingTarget = string | string[];

/** Node-level mapping inside one scheme block (key = node ID of the block's scheme). */
export type SchemeNodeMapping = Record<string, MappingTarget>;

/**
 * Fully-populated directional mapping tables, scoped to their owning scheme:
 * - `toCanonical[sourceSchemeId][sourceNodeId]` -> chimera-lab node ID(s)
 * - `fromCanonical[destinationSchemeId][canonicalNodeId]` -> destination node ID(s)
 * Each block is validated only against the scheme it belongs to.
 */
export type EffectiveMappings = {
  toCanonical: Record<string, SchemeNodeMapping>;
  fromCanonical: Record<string, SchemeNodeMapping>;
};

/** Read an own property of a scoped mapping block (guards prototype keys). */
function ownMapping(
  mappings: Record<string, SchemeNodeMapping>,
  schemeId: string
): SchemeNodeMapping {
  return hasOwn(mappings, schemeId) ? mappings[schemeId]! : {};
}

const TOPIC_SUFFIX = ".topic";

function normalizeKey(value: string): string {
  return value.trim().toLowerCase();
}

function toArray(value: string | string[] | undefined): string[] {
  if (!value) return [];
  return Array.isArray(value) ? value : [value];
}

function hasOwn(obj: Record<string, unknown>, key: string): boolean {
  return Object.prototype.hasOwnProperty.call(obj, key);
}

function getOwnScheme(
  schemes: Record<string, ClassificationScheme>,
  schemeId: string
): ClassificationScheme | undefined {
  return hasOwn(schemes, schemeId) ? schemes[schemeId] : undefined;
}

function compileCodePattern(pattern: string): { regex: RegExp | null; error?: string } {
  try {
    return { regex: new RegExp(pattern) };
  } catch (err) {
    return { regex: null, error: err instanceof Error ? err.message : String(err) };
  }
}

// ─── Topic folder parsing ────────────────────────────────────────────────────

/**
 * Parse a topic folder name following `{code}_{slug}.topic` or `{slug}.topic`.
 */
export function parseTopicFolderName(folderName: string): ParsedTopicFolderName {
  if (!folderName.endsWith(TOPIC_SUFFIX)) {
    return { raw: folderName, isTopic: false, slug: folderName };
  }

  const base = folderName.slice(0, -TOPIC_SUFFIX.length);
  const underscoreIdx = base.indexOf("_");
  if (underscoreIdx > 0 && underscoreIdx < base.length - 1) {
    return {
      raw: folderName,
      isTopic: true,
      code: base.slice(0, underscoreIdx),
      slug: base.slice(underscoreIdx + 1),
    };
  }

  return { raw: folderName, isTopic: true, slug: base };
}

/**
 * Format a topic folder name as `{code}_{slug}.topic` (when code is provided)
 * or `{slug}.topic` (when code is omitted).
 */
export function formatTopicFolderName(slug: string, code?: string): string {
  const cleanSlug = slug.trim();
  const cleanCode = code?.trim();
  return cleanCode ? `${cleanCode}_${cleanSlug}${TOPIC_SUFFIX}` : `${cleanSlug}${TOPIC_SUFFIX}`;
}

// ─── Cascade resolution ──────────────────────────────────────────────────────

export interface EffectiveClassification {
  schemeId: string;
  requireCode: boolean;
  facets: string[];
  schemes: Record<string, ClassificationScheme>;
  nodes: ClassificationNode[];
  aliases: Record<string, string>;
  mappings: EffectiveMappings;
  activeScheme: ClassificationScheme | null;

  collisions: ClassificationCollision[];
  issues: ClassificationIssue[];
}

export interface ClassificationTrace {
  scheme: string;
  requireCode: string;
  facets: string;
  schemes: string;
  nodes: string;
  aliases: string;
  mappings: string;
}

export interface CascadeLevel {
  source: string;
  config?: ClassificationConfig | null;
}

/**
 * Resolve effective classification configuration using nearest-level-wins
 * field-by-field cascade. Levels must be ordered from broadest (org) to
 * nearest (repo).
 */
export function resolveClassificationCascade(levels: CascadeLevel[]): {
  effective: EffectiveClassification;
  trace: ClassificationTrace;
} {
  let schemeId = "chimera-lab";
  let schemeSource = "default";

  let requireCode: boolean | undefined;
  let requireCodeSource = "default";

  let facets: string[] | undefined;
  let facetsSource = "default";

  const mergedSchemes: Record<string, ClassificationScheme> = {
    ...BUILTIN_CLASSIFICATION_SCHEMES,
  };
  let schemesSource = "default";

  const nodeMap = new Map<string, ClassificationNode>();
  let nodesSource = "default";

  const mergedAliases: Record<string, string> = {};
  let aliasesSource = "default";

  const mergedMappings: EffectiveMappings = { toCanonical: {}, fromCanonical: {} };
  let mappingsSource = "default";

  for (const level of levels) {
    const cfg = level.config;
    if (!cfg) continue;

    if (cfg.scheme !== undefined) {
      schemeId = cfg.scheme;
      schemeSource = level.source;
    }

    if (cfg.requireCode !== undefined) {
      requireCode = cfg.requireCode;
      requireCodeSource = level.source;
    }

    if (cfg.facets !== undefined) {
      facets = [...cfg.facets];
      facetsSource = level.source;
    }

    if (cfg.schemes && Object.keys(cfg.schemes).length > 0) {
      for (const [id, scheme] of Object.entries(cfg.schemes)) {
        mergedSchemes[id] = scheme;
      }
      schemesSource = level.source;
    }

    if (cfg.nodes && cfg.nodes.length > 0) {
      for (const node of cfg.nodes) {
        nodeMap.set(node.id, node);
      }
      nodesSource = level.source;
    }

    if (cfg.aliases && Object.keys(cfg.aliases).length > 0) {
      for (const [alias, targetId] of Object.entries(cfg.aliases)) {
        mergedAliases[alias] = targetId;
      }
      aliasesSource = level.source;
    }

    if (cfg.mappings) {
      const { toCanonical, fromCanonical } = cfg.mappings;
      // Scheme-scoped blocks merge per scheme, then per node key (nearest level wins).
      // Computed keys avoid prototype mutation for hostile IDs such as "__proto__".
      for (const [schemeKey, block] of Object.entries(toCanonical ?? {})) {
        mergedMappings.toCanonical = {
          ...mergedMappings.toCanonical,
          [schemeKey]: { ...ownMapping(mergedMappings.toCanonical, schemeKey), ...block },
        };
      }
      for (const [schemeKey, block] of Object.entries(fromCanonical ?? {})) {
        mergedMappings.fromCanonical = {
          ...mergedMappings.fromCanonical,
          [schemeKey]: { ...ownMapping(mergedMappings.fromCanonical, schemeKey), ...block },
        };
      }
      if (toCanonical !== undefined || fromCanonical !== undefined) {
        mappingsSource = level.source;
      }
    }
  }

  // Exact scheme lookup only — scheme IDs never have aliases, guarded against prototype keys.
  const baseScheme = getOwnScheme(mergedSchemes, schemeId) ?? null;
  const issues: ClassificationIssue[] = [];

  if (!baseScheme) {
    issues.push({
      code: "unknown_scheme",
      severity: "error",
      message: `Unknown classification scheme "${schemeId}". Scheme IDs must match exactly (aliases apply only to topics/classes).`,
    });
  } else if (baseScheme.codePattern) {
    const compiled = compileCodePattern(baseScheme.codePattern);
    if (!compiled.regex) {
      issues.push({
        code: "invalid_code_pattern",
        severity: "error",
        message: `Invalid codePattern "${baseScheme.codePattern}" in scheme "${schemeId}": ${compiled.error ?? "syntax error"}`,
      });
    }
  }

  // Merge base scheme nodes with config-level node overrides (nearest level wins).
  const combinedNodeMap = new Map<string, ClassificationNode>();
  if (baseScheme) {
    for (const node of baseScheme.nodes) {
      combinedNodeMap.set(node.id, { ...node });
    }
  }
  for (const [id, override] of nodeMap.entries()) {
    const existing = combinedNodeMap.get(id);
    combinedNodeMap.set(id, existing ? { ...existing, ...override } : { ...override });
  }

  const effectiveNodes = [...combinedNodeMap.values()];
  const effectiveRequireCode = requireCode ?? baseScheme?.requireCode ?? true;
  const effectiveFacets = facets ?? baseScheme?.facets?.map((f) => f.id) ?? [];

  const activeScheme: ClassificationScheme | null = baseScheme
    ? {
        ...baseScheme,
        requireCode: effectiveRequireCode,
        nodes: effectiveNodes,
      }
    : null;

  const collisions = detectNodeCollisions(effectiveNodes, mergedAliases);
  for (const collision of collisions) {
    issues.push({
      code: "collision",
      severity: "error",
      message: `Classification ${collision.kind} collision for "${collision.key}" across nodes: ${collision.nodeIds.join(", ")}`,
      candidates: collision.nodeIds,
    });
  }

  // Validate alias targets and mapping destinations against active nodes and all known schemes.
  // An alias target valid in another known scheme (e.g. inherited org alias after scheme switch)
  // emits a warning rather than an error. Truly unknown targets emit an error.
  if (baseScheme) {
    const activeNodeIdSet = new Set(effectiveNodes.map((n) => n.id));
    const allKnownNodeIds = new Set<string>(activeNodeIdSet);
    for (const scheme of Object.values(mergedSchemes)) {
      for (const node of scheme.nodes) {
        allKnownNodeIds.add(node.id);
      }
    }
    for (const id of nodeMap.keys()) {
      allKnownNodeIds.add(id);
    }

    for (const [alias, targetId] of Object.entries(mergedAliases)) {
      if (activeNodeIdSet.has(targetId)) continue;
      if (allKnownNodeIds.has(targetId)) {
        issues.push({
          code: "unknown_topic",
          severity: "warning",
          message: `Alias "${alias}" targets node "${targetId}", which is valid in another scheme but not in active scheme "${schemeId}".`,
          nodeId: targetId,
        });
      } else {
        issues.push({
          code: "unknown_topic",
          severity: "error",
          message: `Alias "${alias}" points to unknown node "${targetId}" (not found in scheme "${schemeId}" or any known scheme).`,
          nodeId: targetId,
        });
      }
    }
  }

  // Directional mapping validation. Each block is validated against the scheme that owns it,
  // never against the active scheme, so mappings for other schemes produce no false errors.
  issues.push(
    ...validateDirectionalMappings(mergedMappings, {
      activeSchemeId: schemeId,
      activeNodeIds: baseScheme ? new Set(effectiveNodes.map((n) => n.id)) : null,
      schemes: mergedSchemes,
    })
  );

  return {
    effective: {
      schemeId,
      requireCode: effectiveRequireCode,
      facets: effectiveFacets,
      schemes: mergedSchemes,
      nodes: effectiveNodes,
      aliases: mergedAliases,
      mappings: mergedMappings,
      activeScheme,
      collisions,
      issues,
    },
    trace: {
      scheme: schemeSource,
      requireCode: requireCodeSource,
      facets: facetsSource,
      schemes: schemesSource,
      nodes: nodesSource,
      aliases: aliasesSource,
      mappings: mappingsSource,
    },
  };
}

// ─── Directional mapping validation ──────────────────────────────────────────

const CANONICAL_SCHEME_ID = "chimera-lab";

interface MappingValidationContext {
  activeSchemeId: string;
  /** Active scheme node IDs (with config overrides applied), or null if the scheme is unknown. */
  activeNodeIds: Set<string> | null;
  schemes: Record<string, ClassificationScheme>;
}

function isKnownMappingScheme(schemeKey: string, ctx: MappingValidationContext): boolean {
  if (schemeKey === ctx.activeSchemeId) return ctx.activeNodeIds !== null;
  return getOwnScheme(ctx.schemes, schemeKey) !== undefined;
}

function nodeIdsOfMappingScheme(schemeKey: string, ctx: MappingValidationContext): Set<string> {
  if (schemeKey === ctx.activeSchemeId && ctx.activeNodeIds) return ctx.activeNodeIds;
  const scheme = getOwnScheme(ctx.schemes, schemeKey);
  return new Set((scheme?.nodes ?? []).map((n) => n.id));
}

/**
 * Validate each directional mapping block against the scheme that owns it:
 * - `toCanonical[srcScheme]`: keys are source-scheme node IDs; values are chimera-lab node IDs.
 * - `fromCanonical[dstScheme]`: keys are chimera-lab node IDs; values are destination-scheme node IDs.
 * Unknown block keys are errors. Several canonical keys mapping to one destination node are a
 * deterministic lossy (N:1) warning, even if only one of them has a folder in a given repository.
 */
function validateDirectionalMappings(
  mappings: EffectiveMappings,
  ctx: MappingValidationContext
): ClassificationIssue[] {
  const issues: ClassificationIssue[] = [];
  const canonicalIds = nodeIdsOfMappingScheme(CANONICAL_SCHEME_ID, ctx);

  for (const srcScheme of Object.keys(mappings.toCanonical).sort()) {
    if (srcScheme === CANONICAL_SCHEME_ID) {
      issues.push({
        code: "unmapped_source",
        severity: "error",
        message: `toCanonical cannot be keyed by "${CANONICAL_SCHEME_ID}"; it is the pivot target.`,
      });
      continue;
    }
    if (!isKnownMappingScheme(srcScheme, ctx)) {
      issues.push({
        code: "unknown_scheme",
        severity: "error",
        message: `toCanonical block keyed by unknown source scheme "${srcScheme}".`,
      });
      continue;
    }
    const srcNodes = nodeIdsOfMappingScheme(srcScheme, ctx);
    const block = mappings.toCanonical[srcScheme] ?? {};
    for (const nodeId of Object.keys(block).sort()) {
      if (!srcNodes.has(nodeId)) {
        issues.push({
          code: "unmapped_source",
          severity: "error",
          message: `toCanonical["${srcScheme}"] key "${nodeId}" is not a node of scheme "${srcScheme}".`,
          nodeId,
        });
      }
      for (const targetId of toArray(block[nodeId]!)) {
        if (!canonicalIds.has(targetId)) {
          issues.push({
            code: "unmapped_target",
            severity: "error",
            message: `toCanonical["${srcScheme}"]["${nodeId}"] points to unknown chimera-lab node "${targetId}".`,
            nodeId: targetId,
          });
        }
      }
    }
  }

  for (const dstScheme of Object.keys(mappings.fromCanonical).sort()) {
    if (dstScheme === CANONICAL_SCHEME_ID) {
      issues.push({
        code: "unmapped_target",
        severity: "error",
        message: `fromCanonical cannot be keyed by "${CANONICAL_SCHEME_ID}"; it is the pivot source.`,
      });
      continue;
    }
    if (!isKnownMappingScheme(dstScheme, ctx)) {
      issues.push({
        code: "unknown_scheme",
        severity: "error",
        message: `fromCanonical block keyed by unknown destination scheme "${dstScheme}".`,
      });
      continue;
    }
    const dstNodes = nodeIdsOfMappingScheme(dstScheme, ctx);
    const block = mappings.fromCanonical[dstScheme] ?? {};
    const incoming = new Map<string, string[]>();
    for (const canonId of Object.keys(block).sort()) {
      if (!canonicalIds.has(canonId)) {
        issues.push({
          code: "unmapped_source",
          severity: "error",
          message: `fromCanonical["${dstScheme}"] key "${canonId}" is not a chimera-lab node.`,
          nodeId: canonId,
        });
      }
      for (const targetId of toArray(block[canonId]!)) {
        if (!dstNodes.has(targetId)) {
          issues.push({
            code: "unmapped_target",
            severity: "error",
            message: `fromCanonical["${dstScheme}"]["${canonId}"] points to unknown node "${targetId}" of scheme "${dstScheme}".`,
            nodeId: targetId,
          });
          continue;
        }
        if (canonicalIds.has(canonId)) {
          const list = incoming.get(targetId) ?? [];
          list.push(canonId);
          incoming.set(targetId, list);
        }
      }
    }
    for (const targetId of [...incoming.keys()].sort()) {
      const sources = [...new Set(incoming.get(targetId)!)].sort();
      if (sources.length > 1) {
        issues.push({
          code: "lossy_pivot",
          severity: "warning",
          message: `fromCanonical["${dstScheme}"] maps several chimera-lab nodes (${sources.join(", ")}) to "${targetId}"; the conversion is lossy (N:1).`,
          nodeId: targetId,
          candidates: sources,
        });
      }
    }
  }

  return issues;
}

// ─── Collision detection & alias resolution ──────────────────────────────────

/**
 * Deterministically detect collisions across node IDs, codes, slugs, and aliases.
 * Output is sorted by `(kind, key)` and `nodeIds`.
 */
export function detectNodeCollisions(
  nodes: ClassificationNode[],
  extraAliases: Record<string, string> = {}
): ClassificationCollision[] {
  const buckets = {
    id: new Map<string, Set<string>>(),
    code: new Map<string, Set<string>>(),
    slug: new Map<string, Set<string>>(),
    alias: new Map<string, Set<string>>(),
  };

  const add = (kind: ClassificationCollision["kind"], rawKey: string, nodeId: string): void => {
    const key = normalizeKey(rawKey);
    if (!key) return;
    const map = buckets[kind];
    let set = map.get(key);
    if (!set) {
      set = new Set<string>();
      map.set(key, set);
    }
    set.add(nodeId);
  };

  for (const node of nodes) {
    add("id", node.id, node.id);
    if (node.code) add("code", node.code, node.id);
    add("slug", node.slug ?? node.id, node.id);
    for (const alias of node.aliases ?? []) {
      add("alias", alias, node.id);
    }
  }

  for (const [alias, targetId] of Object.entries(extraAliases)) {
    add("alias", alias, targetId);
  }

  const collisions: ClassificationCollision[] = [];
  const kinds: ClassificationCollision["kind"][] = ["id", "code", "slug", "alias"];

  for (const kind of kinds) {
    const keys = [...buckets[kind].keys()].sort((a, b) => a.localeCompare(b));
    for (const key of keys) {
      const ids = [...(buckets[kind].get(key) ?? [])].sort((a, b) => a.localeCompare(b));
      if (ids.length > 1) {
        collisions.push({ kind, key, nodeIds: ids });
      }
    }
  }

  return collisions;
}

export type AliasResolutionResult =
  | { status: "resolved"; node: ClassificationNode; matchedBy: "id" | "code" | "slug" | "alias" }
  | { status: "ambiguous"; key: string; candidates: string[]; matchedBy: "code" | "slug" | "alias" }
  | { status: "unmapped"; key: string };

/**
 * Resolve a topic/class token (ID, code, slug, or alias) against a scheme's nodes.
 * Never resolves scheme IDs.
 */
export function resolveTopicToken(
  token: string,
  nodes: ClassificationNode[],
  extraAliases: Record<string, string> = {}
): AliasResolutionResult {
  const key = normalizeKey(token);
  if (!key) return { status: "unmapped", key };

  const byId = nodes.filter((n) => normalizeKey(n.id) === key);
  if (byId.length === 1) return { status: "resolved", node: byId[0]!, matchedBy: "id" };

  const byCode = nodes.filter((n) => n.code && normalizeKey(n.code) === key);
  if (byCode.length === 1) return { status: "resolved", node: byCode[0]!, matchedBy: "code" };
  if (byCode.length > 1) {
    return {
      status: "ambiguous",
      key,
      candidates: byCode.map((n) => n.id).sort((a, b) => a.localeCompare(b)),
      matchedBy: "code",
    };
  }

  const bySlug = nodes.filter((n) => normalizeKey(n.slug ?? n.id) === key);
  if (bySlug.length === 1) return { status: "resolved", node: bySlug[0]!, matchedBy: "slug" };
  if (bySlug.length > 1) {
    return {
      status: "ambiguous",
      key,
      candidates: bySlug.map((n) => n.id).sort((a, b) => a.localeCompare(b)),
      matchedBy: "slug",
    };
  }

  const aliasMatches = new Set<string>();
  for (const node of nodes) {
    if ((node.aliases ?? []).some((a) => normalizeKey(a) === key)) {
      aliasMatches.add(node.id);
    }
  }
  for (const [alias, targetId] of Object.entries(extraAliases)) {
    if (normalizeKey(alias) === key) {
      aliasMatches.add(targetId);
    }
  }

  const sortedAliasIds = [...aliasMatches].sort((a, b) => a.localeCompare(b));
  if (sortedAliasIds.length === 1) {
    const node = nodes.find((n) => n.id === sortedAliasIds[0]);
    if (node) return { status: "resolved", node, matchedBy: "alias" };
    return { status: "unmapped", key };
  }
  if (sortedAliasIds.length > 1) {
    return { status: "ambiguous", key, candidates: sortedAliasIds, matchedBy: "alias" };
  }

  return { status: "unmapped", key };
}

// ─── Validation ──────────────────────────────────────────────────────────────

export interface ValidateTopicInput {
  folderName: string;
  path?: string;
  gitInitialized?: boolean;
  /** Override code provided interactively (e.g., from TTY prompt). */
  providedCode?: string;
  /** Whether the caller is running in an interactive TTY. */
  isTTY?: boolean;
}

export interface TopicClassificationResult {
  folderName: string;
  path?: string;
  parsed: ParsedTopicFolderName;
  effectiveCode?: string;
  schemeId: string;
  matchedNode?: ClassificationNode;
  isSupport: boolean;
  gitInitialized: boolean;
  status: TopicVerificationStatus;
  needsCodePrompt: boolean;
  needsGitPrompt: boolean;
  issues: ClassificationIssue[];
}

/**
 * Classify and validate a single topic folder against an effective classification.
 *
 * Rules:
 * - Support nodes (code `0` or `isSupport: true`) are non-failing.
 * - `chimera-lab` codes are optional; other schemes require codes.
 * - Missing/invalid/ambiguous required codes trigger prompt in TTY, or mark
 *   `unverified` without prompting in non-TTY.
 * - Missing `.git` marks uninitialized submodule (promptable in TTY, `unverified` in non-TTY).
 */
export function evaluateTopicFolder(
  input: ValidateTopicInput,
  effective: EffectiveClassification
): TopicClassificationResult {
  const parsed = parseTopicFolderName(input.folderName);
  const effectiveCode = input.providedCode?.trim() || parsed.code;
  const gitInitialized = input.gitInitialized ?? true;
  const isTTY = Boolean(input.isTTY);
  const issues: ClassificationIssue[] = [];

  if (!effective.activeScheme) {
    issues.push({
      code: "unknown_scheme",
      severity: "error",
      message: `Unknown classification scheme "${effective.schemeId}".`,
      path: input.path,
    });
    return {
      folderName: input.folderName,
      path: input.path,
      parsed,
      effectiveCode,
      schemeId: effective.schemeId,
      isSupport: false,
      gitInitialized,
      status: "invalid",
      needsCodePrompt: false,
      needsGitPrompt: false,
      issues,
    };
  }

  const nodes = effective.nodes;
  const aliases = effective.aliases;

  let matchedNode: ClassificationNode | undefined;
  let ambiguousCodeCandidates: string[] | undefined;

  if (effectiveCode) {
    const codeRes = resolveTopicToken(effectiveCode, nodes, aliases);
    if (codeRes.status === "resolved") {
      matchedNode = codeRes.node;
    } else if (codeRes.status === "ambiguous") {
      ambiguousCodeCandidates = codeRes.candidates;
      issues.push({
        code: "ambiguous_code",
        severity: isTTY ? "warning" : "warning",
        message: `Ambiguous code "${effectiveCode}" matches multiple nodes: ${codeRes.candidates.join(", ")}.`,
        path: input.path,
        candidates: codeRes.candidates,
      });
    }
  }

  if (!matchedNode && !ambiguousCodeCandidates) {
    const slugRes = resolveTopicToken(parsed.slug, nodes, aliases);
    if (slugRes.status === "resolved") {
      matchedNode = slugRes.node;
    } else if (slugRes.status === "ambiguous") {
      issues.push({
        code: "ambiguous_alias",
        severity: "warning",
        message: `Ambiguous topic "${parsed.slug}" matches multiple nodes: ${slugRes.candidates.join(", ")}.`,
        path: input.path,
        candidates: slugRes.candidates,
      });
    }
  }

  const isSupport = Boolean(matchedNode?.isSupport || effectiveCode === "0");

  let needsCodePrompt = false;
  let needsGitPrompt = false;
  let status: TopicVerificationStatus = "valid";

  // Check required code rule
  const compiledPattern = effective.activeScheme.codePattern
    ? compileCodePattern(effective.activeScheme.codePattern)
    : null;
  if (compiledPattern && !compiledPattern.regex) {
    issues.push({
      code: "invalid_code_pattern",
      severity: "error",
      message: `Invalid codePattern "${effective.activeScheme.codePattern}" in scheme "${effective.schemeId}": ${compiledPattern.error ?? "syntax error"}`,
      path: input.path,
    });
    status = "invalid";
  }

  const patternRe = compiledPattern?.regex ?? null;

  if (effective.requireCode && !isSupport) {
    if (!effectiveCode) {
      needsCodePrompt = isTTY;
      if (status !== "invalid") status = "unverified";
      issues.push({
        code: "missing_code",
        severity: "warning",
        message: `Scheme "${effective.schemeId}" requires a "{code}_" prefix for "${input.folderName}".`,
        path: input.path,
      });
    } else if (ambiguousCodeCandidates) {
      needsCodePrompt = isTTY;
      if (status !== "invalid") status = "unverified";
    } else if (patternRe && !patternRe.test(effectiveCode)) {
      needsCodePrompt = isTTY;
      if (status !== "invalid") status = "unverified";
      issues.push({
        code: "invalid_code",
        severity: "warning",
        message: `Code "${effectiveCode}" does not match pattern /${effective.activeScheme.codePattern}/ for scheme "${effective.schemeId}".`,
        path: input.path,
      });
    }
  } else if (effectiveCode && patternRe && !isSupport) {
    if (!patternRe.test(effectiveCode)) {
      issues.push({
        code: "invalid_code",
        severity: "warning",
        message: `Code "${effectiveCode}" does not match pattern /${effective.activeScheme.codePattern}/ for scheme "${effective.schemeId}".`,
        path: input.path,
      });
      if (status === "valid") status = "unverified";
    }
  }

  // Check git initialization for submodules
  if (!gitInitialized) {
    needsGitPrompt = isTTY;
    if (status === "valid") status = "unverified";
    issues.push({
      code: "uninitialized_submodule",
      severity: "warning",
      message: `Directory "${input.folderName}" is missing .git (uninitialized submodule).`,
      path: input.path,
    });
  }

  // Unknown topic is a non-failing info notice for support nodes, warning otherwise
  if (!matchedNode && !ambiguousCodeCandidates && !isSupport) {
    issues.push({
      code: "unknown_topic",
      severity: "info",
      message: `Topic "${input.folderName}" did not match a declared node in scheme "${effective.schemeId}".`,
      path: input.path,
    });
  }

  return {
    folderName: input.folderName,
    path: input.path,
    parsed,
    effectiveCode,
    schemeId: effective.schemeId,
    matchedNode,
    isSupport,
    gitInitialized,
    status,
    needsCodePrompt,
    needsGitPrompt,
    issues,
  };
}

// ─── Canonical pivot conversion (old -> chimera-lab -> new) ──────────────────

export interface PivotTransitionStep {
  sourceScheme: string;
  targetScheme: string;
  sourceNodeId: string;
  canonicalNodeIds: string[];
  targetNodeIds: string[];
  status: "exact" | "lossy" | "unmapped" | "ambiguous";
  issues: ClassificationIssue[];
}

/**
 * Convert a topic/class node between any two schemes strictly via the
 * canonical `chimera-lab` pivot (`old -> chimera-lab -> new`).
 *
 * `mappings.toCanonical` overrides source -> chimera-lab lookups (keyed by source node ID).
 * `mappings.fromCanonical` overrides chimera-lab -> destination lookups (keyed by canonical ID).
 */
export function resolvePivotTransition(
  sourceToken: string,
  sourceSchemeId: string,
  targetSchemeId: string,
  schemes: Record<string, ClassificationScheme> = BUILTIN_CLASSIFICATION_SCHEMES,
  mappings: EffectiveMappings = { toCanonical: {}, fromCanonical: {} }
): PivotTransitionStep {
  const toCanonical = ownMapping(mappings.toCanonical, sourceSchemeId);
  const fromCanonical = ownMapping(mappings.fromCanonical, targetSchemeId);
  const issues: ClassificationIssue[] = [];
  const sourceScheme = getOwnScheme(schemes, sourceSchemeId) ?? getBuiltinScheme(sourceSchemeId);
  const targetScheme = getOwnScheme(schemes, targetSchemeId) ?? getBuiltinScheme(targetSchemeId);
  const canonicalScheme = getOwnScheme(schemes, "chimera-lab") ?? getBuiltinScheme("chimera-lab");

  if (!sourceScheme) {
    issues.push({
      code: "unknown_scheme",
      severity: "error",
      message: `Unknown source scheme "${sourceSchemeId}".`,
    });
    return {
      sourceScheme: sourceSchemeId,
      targetScheme: targetSchemeId,
      sourceNodeId: sourceToken,
      canonicalNodeIds: [],
      targetNodeIds: [],
      status: "unmapped",
      issues,
    };
  }

  if (!targetScheme || !canonicalScheme) {
    issues.push({
      code: "unknown_scheme",
      severity: "error",
      message: `Unknown target scheme "${targetSchemeId}".`,
    });
    return {
      sourceScheme: sourceSchemeId,
      targetScheme: targetSchemeId,
      sourceNodeId: sourceToken,
      canonicalNodeIds: [],
      targetNodeIds: [],
      status: "unmapped",
      issues,
    };
  }

  const srcRes = resolveTopicToken(sourceToken, sourceScheme.nodes);
  if (srcRes.status === "ambiguous") {
    issues.push({
      code: "ambiguous_alias",
      severity: "error",
      message: `Ambiguous source token "${sourceToken}" in scheme "${sourceSchemeId}": ${srcRes.candidates.join(", ")}.`,
      candidates: srcRes.candidates,
    });
    return {
      sourceScheme: sourceSchemeId,
      targetScheme: targetSchemeId,
      sourceNodeId: sourceToken,
      canonicalNodeIds: [],
      targetNodeIds: [],
      status: "ambiguous",
      issues,
    };
  }

  if (srcRes.status === "unmapped") {
    issues.push({
      code: "unmapped_source",
      severity: "warning",
      message: `Source token "${sourceToken}" not found in scheme "${sourceSchemeId}".`,
    });
    return {
      sourceScheme: sourceSchemeId,
      targetScheme: targetSchemeId,
      sourceNodeId: sourceToken,
      canonicalNodeIds: [],
      targetNodeIds: [],
      status: "unmapped",
      issues,
    };
  }

  const sourceNode = srcRes.node;

  // Identity transition: same source and target scheme maps directly to itself.
  if (sourceSchemeId === targetSchemeId) {
    const canonicalIds =
      sourceSchemeId === "chimera-lab"
        ? [sourceNode.id]
        : [
            ...new Set(
              toArray(
                hasOwn(toCanonical, sourceNode.id)
                  ? toCanonical[sourceNode.id]
                  : sourceNode.canonicalRef
              )
            ),
          ].sort((a, b) => a.localeCompare(b));
    return {
      sourceScheme: sourceSchemeId,
      targetScheme: targetSchemeId,
      sourceNodeId: sourceNode.id,
      canonicalNodeIds: canonicalIds,
      targetNodeIds: [sourceNode.id],
      status: "exact",
      issues,
    };
  }

  // Step 1: source -> chimera-lab
  let canonicalNodeIds: string[];
  if (sourceSchemeId === "chimera-lab") {
    canonicalNodeIds = [sourceNode.id];
  } else {
    const mapped = hasOwn(toCanonical, sourceNode.id)
      ? toCanonical[sourceNode.id]
      : sourceNode.canonicalRef;
    canonicalNodeIds = [...new Set(toArray(mapped))].sort((a, b) => a.localeCompare(b));
  }

  if (canonicalNodeIds.length === 0) {
    issues.push({
      code: "unmapped_source",
      severity: "warning",
      message: `Node "${sourceNode.id}" in scheme "${sourceSchemeId}" has no canonical mapping to "chimera-lab".`,
      nodeId: sourceNode.id,
    });
    return {
      sourceScheme: sourceSchemeId,
      targetScheme: targetSchemeId,
      sourceNodeId: sourceNode.id,
      canonicalNodeIds: [],
      targetNodeIds: [],
      status: "unmapped",
      issues,
    };
  }

  // Reject canonical mapping targets that do not exist in chimera-lab.
  const canonicalIdSet = new Set(canonicalScheme.nodes.map((n) => n.id));
  const unknownCanonical = canonicalNodeIds.filter((id) => !canonicalIdSet.has(id));
  if (unknownCanonical.length > 0) {
    issues.push({
      code: "unmapped_target",
      severity: "error",
      message: `Canonical mapping from ${sourceSchemeId}:${sourceNode.id} references unknown chimera-lab node(s): ${unknownCanonical.join(", ")}.`,
      nodeId: sourceNode.id,
      candidates: unknownCanonical,
    });
    return {
      sourceScheme: sourceSchemeId,
      targetScheme: targetSchemeId,
      sourceNodeId: sourceNode.id,
      canonicalNodeIds,
      targetNodeIds: [],
      status: "unmapped",
      issues,
    };
  }

  // Step 2: chimera-lab -> target
  const targetIdSet = new Set(targetScheme.nodes.map((n) => n.id));
  let targetNodeIds: string[];
  if (targetSchemeId === "chimera-lab") {
    targetNodeIds = canonicalNodeIds;
  } else {
    const matched = new Set<string>();
    const unknownTargets: string[] = [];
    for (const canonId of canonicalNodeIds) {
      const override = hasOwn(fromCanonical, canonId) ? toArray(fromCanonical[canonId]) : [];
      if (override.length > 0) {
        for (const id of override) {
          if (!targetIdSet.has(id)) {
            unknownTargets.push(id);
          } else {
            matched.add(id);
          }
        }
        continue;
      }
      for (const tNode of targetScheme.nodes) {
        if (toArray(tNode.canonicalRef).includes(canonId)) {
          matched.add(tNode.id);
        }
      }
    }
    if (unknownTargets.length > 0) {
      const sortedUnknown = [...new Set(unknownTargets)].sort((a, b) => a.localeCompare(b));
      issues.push({
        code: "unmapped_target",
        severity: "error",
        message: `Mapping to scheme "${targetSchemeId}" references unknown target node(s): ${sortedUnknown.join(", ")}.`,
        nodeId: sourceNode.id,
        candidates: sortedUnknown,
      });
      return {
        sourceScheme: sourceSchemeId,
        targetScheme: targetSchemeId,
        sourceNodeId: sourceNode.id,
        canonicalNodeIds,
        targetNodeIds: [],
        status: "unmapped",
        issues,
      };
    }
    targetNodeIds = [...matched].sort((a, b) => a.localeCompare(b));
  }

  if (targetNodeIds.length === 0) {
    issues.push({
      code: "unmapped_target",
      severity: "warning",
      message: `Canonical node(s) [${canonicalNodeIds.join(", ")}] have no target mapping in scheme "${targetSchemeId}".`,
      nodeId: sourceNode.id,
      candidates: canonicalNodeIds,
    });
    return {
      sourceScheme: sourceSchemeId,
      targetScheme: targetSchemeId,
      sourceNodeId: sourceNode.id,
      canonicalNodeIds,
      targetNodeIds: [],
      status: "unmapped",
      issues,
    };
  }

  // Detect lossy 1:N and N:1 mappings deterministically.
  const lossyReasons: string[] = [];
  if (canonicalNodeIds.length > 1 || targetNodeIds.length > 1) {
    lossyReasons.push("multi-target");
  }

  if (sourceSchemeId !== "chimera-lab") {
    const sharedSourceIds = new Set<string>();
    for (const sNode of sourceScheme.nodes) {
      if (sNode.id === sourceNode.id) continue;
      const otherCanonical = toArray(
        hasOwn(toCanonical, sNode.id) ? toCanonical[sNode.id] : sNode.canonicalRef
      );
      if (otherCanonical.some((id) => canonicalNodeIds.includes(id))) {
        sharedSourceIds.add(sNode.id);
      }
    }
    if (sharedSourceIds.size > 0) {
      const sortedOthers = [...sharedSourceIds].sort((a, b) => a.localeCompare(b));
      lossyReasons.push(`many-to-one with [${sortedOthers.join(", ")}]`);
    }
  }

  // Target-side N:1: several explicit canonical keys feed one destination node. This is lossy
  // even when only one of those canonical nodes is represented by the current folder set.
  if (targetSchemeId !== "chimera-lab") {
    for (const tId of targetNodeIds) {
      const feeders = Object.keys(fromCanonical)
        .filter((canonId) => toArray(fromCanonical[canonId]).includes(tId))
        .sort((a, b) => a.localeCompare(b));
      if (feeders.length > 1) {
        lossyReasons.push(`many-to-one from [${feeders.join(", ")}] into "${tId}"`);
      }
    }
  }

  const isLossy = lossyReasons.length > 0;
  if (isLossy) {
    issues.push({
      code: "lossy_pivot",
      severity: "warning",
      message: `Pivot transition ${sourceSchemeId}:${sourceNode.id} -> chimera-lab:[${canonicalNodeIds.join(",")}] -> ${targetSchemeId}:[${targetNodeIds.join(",")}] is lossy (${lossyReasons.join("; ")}).`,
      nodeId: sourceNode.id,
      candidates: targetNodeIds,
    });
  }

  return {
    sourceScheme: sourceSchemeId,
    targetScheme: targetSchemeId,
    sourceNodeId: sourceNode.id,
    canonicalNodeIds,
    targetNodeIds,
    status: isLossy ? "lossy" : "exact",
    issues,
  };
}
