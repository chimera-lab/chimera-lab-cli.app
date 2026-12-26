/**
 * Classification service and recursive topic walker.
 *
 * All filesystem and git-presence checks live here in @chimera-lab/services,
 * never in @chimera-lab/core.
 */

import { existsSync, readdirSync, statSync } from "node:fs";
import { basename, dirname, join, relative, resolve } from "node:path";
import {
  ConfigSchema,
  evaluateTopicFolder,
  resolveClassificationCascade,
  resolvePivotTransition,
  type CascadeLevel,
  type ClassificationConfig,
  type ClassificationIssue,
  type ClassificationTrace,
  type EffectiveClassification,
  type PivotTransitionStep,
  type TopicClassificationResult,
} from "@chimera-lab/core";
import { readValidatedJsonFile } from "./json-io.js";
import { resolveTargetOrgRoot } from "./path-resolver.js";

const IGNORED_DIRS = new Set([".git", ".chimera-lab", "node_modules", "dist", "coverage"]);
const TOPIC_SUFFIX = ".topic";

export interface DiscoveredTopicEntry {
  folderName: string;
  path: string;
  relativePath: string;
  depth: number;
  gitInitialized: boolean;
  configPath: string | null;
  effective: EffectiveClassification;
  trace: ClassificationTrace;
}

export interface WalkTopicOptions {
  /** Override scheme ID at the root of the walk (equivalent to CLI --scheme). */
  schemeOverride?: string;
  /** Optional parent config levels (e.g., org config) applied before rootPath. */
  baseLevels?: CascadeLevel[];
  /** Maximum recursion depth (undefined = unlimited). */
  maxDepth?: number;
}

export interface ClassificationSummary {
  total: number;
  valid: number;
  unverified: number;
  invalid: number;
  support: number;
  uninitialized: number;
}

export interface ClassifyDirectoryOptions extends WalkTopicOptions {
  isTTY?: boolean;
  /** Optional map of absolute/relative path -> code supplied by caller/prompt. */
  codeOverrides?: Record<string, string>;
}

export interface ClassifyDirectoryReport {
  rootPath: string;
  rootEffective: EffectiveClassification;
  rootTrace: ClassificationTrace;
  configIssues: ClassificationIssue[];
  entries: Array<DiscoveredTopicEntry & { result: TopicClassificationResult }>;
  summary: ClassificationSummary;
}

export interface ValidateDirectoryReport extends ClassifyDirectoryReport {
  isValid: boolean;
  issues: ClassificationIssue[];
}

export interface MigratePreviewEntry {
  folderName: string;
  relativePath: string;
  sourceScheme: string;
  targetScheme: string;
  transition: PivotTransitionStep;
}

export interface MigratePreviewReport {
  rootPath: string;
  targetScheme: string;
  entries: MigratePreviewEntry[];
  issues: ClassificationIssue[];
}

export interface NotImplementedResult {
  implemented: false;
  message: "Not implemented yet";
}

/**
 * Load `.chimera-lab/config.json` from a directory if it exists.
 * Surfaces an `invalid_config` error issue on read, parse, or schema validation failure.
 */
function loadDirClassification(dirPath: string): {
  configPath: string | null;
  classification: ClassificationConfig | null;
  issue: ClassificationIssue | null;
} {
  const configPath = join(dirPath, ".chimera-lab", "config.json");
  if (!existsSync(configPath)) {
    return { configPath: null, classification: null, issue: null };
  }
  const parsed = readValidatedJsonFile(configPath, ConfigSchema);
  if (parsed.error) {
    const details = parsed.error.issues?.length
      ? `: ${parsed.error.issues.map((i) => `${i.path || "<root>"} ${i.message}`).join("; ")}`
      : "";
    return {
      configPath,
      classification: null,
      issue: {
        code: "invalid_config",
        severity: "error",
        message: `Invalid config at "${configPath}": ${parsed.error.message}${details}`,
        path: configPath,
      },
    };
  }
  return {
    configPath,
    classification: parsed.data?.classification ?? null,
    issue: null,
  };
}

/**
 * Load ancestor `.chimera-lab/config.json` files strictly between the target's
 * anchor root (see `resolveTargetOrgRoot`) and `targetPath`, ordered general-to-nearest.
 * An unusable `CHIMERA_LAB_CLI_ORG_PATH` yields an `invalid_org_path` error issue.
 * If no anchor exists above `targetPath`, no ancestors are loaded.
 */
function loadAncestorClassificationLevels(targetPath: string): {
  levels: CascadeLevel[];
  issues: ClassificationIssue[];
} {
  const absTarget = resolve(targetPath);
  const issues: ClassificationIssue[] = [];
  const anchor = resolveTargetOrgRoot(absTarget);

  if (anchor.invalidOverride) {
    issues.push({
      code: "invalid_org_path",
      severity: "error",
      message: `CHIMERA_LAB_CLI_ORG_PATH "${anchor.invalidOverride.path}" ${anchor.invalidOverride.reason}; ignoring it and using detected root.`,
      path: anchor.invalidOverride.path,
    });
  }

  const orgRoot = anchor.root;
  if (!orgRoot || orgRoot === absTarget) {
    return { levels: [], issues };
  }

  const ancestors: string[] = [];
  let current = dirname(absTarget);

  for (;;) {
    ancestors.push(current);
    if (current === orgRoot) break;
    const parent = dirname(current);
    if (parent === current) break;
    current = parent;
  }

  // Broadest (anchor root) first -> nearest parent last
  ancestors.reverse();

  const levels: CascadeLevel[] = [];

  for (const dir of ancestors) {
    const loaded = loadDirClassification(dir);
    if (loaded.issue) issues.push(loaded.issue);
    if (loaded.classification) {
      levels.push({ source: loaded.configPath ?? dir, config: loaded.classification });
    }
  }

  return { levels, issues };
}

/**
 * Determine whether a directory is initialized as a git repository or submodule
 * by checking `.git` presence (directory or gitdir pointer file).
 */
export function hasGitDirectory(dirPath: string): boolean {
  return existsSync(join(dirPath, ".git"));
}

/**
 * Recursively walk a directory tree, discovering `.topic` folders and resolving
 * the nearest-level-wins classification config cascade at every directory level.
 * Inherits ancestor `.chimera-lab/config.json` files from the target's org root
 * through the target path (independent of `process.cwd()`).
 */
export function walkTopicTree(
  rootPath: string,
  options: WalkTopicOptions = {}
): {
  rootEffective: EffectiveClassification;
  rootTrace: ClassificationTrace;
  configIssues: ClassificationIssue[];
  entries: DiscoveredTopicEntry[];
} {
  const absRoot = resolve(rootPath);
  const configIssues: ClassificationIssue[] = [];

  if (!existsSync(absRoot)) {
    configIssues.push({
      code: "invalid_config",
      severity: "error",
      message: `Target path does not exist: "${rootPath}".`,
      path: rootPath,
    });
    const fallback = resolveClassificationCascade(options.baseLevels ?? []);
    return {
      rootEffective: fallback.effective,
      rootTrace: fallback.trace,
      configIssues,
      entries: [],
    };
  }

  if (!statSync(absRoot).isDirectory()) {
    configIssues.push({
      code: "invalid_config",
      severity: "error",
      message: `Target path is not a directory: "${rootPath}".`,
      path: rootPath,
    });
    const fallback = resolveClassificationCascade(options.baseLevels ?? []);
    return {
      rootEffective: fallback.effective,
      rootTrace: fallback.trace,
      configIssues,
      entries: [],
    };
  }

  const baseLevels: CascadeLevel[] = [...(options.baseLevels ?? [])];
  const ancestorCascade = loadAncestorClassificationLevels(absRoot);
  configIssues.push(...ancestorCascade.issues);
  baseLevels.push(...ancestorCascade.levels);

  const rootCfg = loadDirClassification(absRoot);
  if (rootCfg.issue) configIssues.push(rootCfg.issue);
  if (rootCfg.classification) {
    baseLevels.push({ source: rootCfg.configPath ?? absRoot, config: rootCfg.classification });
  }

  const rootResolved = resolveClassificationCascade(
    options.schemeOverride
      ? [...baseLevels, { source: "cli", config: { scheme: options.schemeOverride } }]
      : baseLevels
  );

  const entries: DiscoveredTopicEntry[] = [];

  const visit = (dirPath: string, depth: number, inheritedLevels: CascadeLevel[]): void => {
    if (options.maxDepth !== undefined && depth > options.maxDepth) return;

    let dirents;
    try {
      dirents = readdirSync(dirPath, { withFileTypes: true });
    } catch {
      return;
    }

    // Sort deterministically by folder name
    dirents.sort((a, b) => a.name.localeCompare(b.name));

    for (const dirent of dirents) {
      if (!dirent.isDirectory()) continue;
      if (IGNORED_DIRS.has(dirent.name)) continue;

      const childPath = join(dirPath, dirent.name);
      const childCfg = loadDirClassification(childPath);
      if (childCfg.issue) configIssues.push(childCfg.issue);
      const nextLevels: CascadeLevel[] = childCfg.classification
        ? [
            ...inheritedLevels,
            { source: childCfg.configPath ?? childPath, config: childCfg.classification },
          ]
        : inheritedLevels;

      if (dirent.name.endsWith(TOPIC_SUFFIX)) {
        const effectiveLevels = options.schemeOverride
          ? [...nextLevels, { source: "cli", config: { scheme: options.schemeOverride } }]
          : nextLevels;
        const resolved = resolveClassificationCascade(effectiveLevels);
        entries.push({
          folderName: dirent.name,
          path: childPath,
          relativePath: relative(absRoot, childPath) || basename(childPath),
          depth,
          gitInitialized: hasGitDirectory(childPath),
          configPath: childCfg.configPath,
          effective: resolved.effective,
          trace: resolved.trace,
        });
      }

      visit(childPath, depth + 1, nextLevels);
    }
  };

  visit(absRoot, 0, baseLevels);

  return {
    rootEffective: rootResolved.effective,
    rootTrace: rootResolved.trace,
    configIssues,
    entries,
  };
}

/**
 * Classify all `.topic` folders under `rootPath` using the resolved cascade.
 */
export function classifyDirectory(
  rootPath: string,
  options: ClassifyDirectoryOptions = {}
): ClassifyDirectoryReport {
  const { rootEffective, rootTrace, configIssues, entries } = walkTopicTree(rootPath, options);
  const summary: ClassificationSummary = {
    total: 0,
    valid: 0,
    unverified: 0,
    invalid: 0,
    support: 0,
    uninitialized: 0,
  };

  const classified = entries.map((entry) => {
    const providedCode =
      options.codeOverrides?.[entry.path] ?? options.codeOverrides?.[entry.relativePath];
    const result = evaluateTopicFolder(
      {
        folderName: entry.folderName,
        path: entry.relativePath,
        gitInitialized: entry.gitInitialized,
        providedCode,
        isTTY: options.isTTY,
      },
      entry.effective
    );

    summary.total += 1;
    summary[result.status] += 1;
    if (result.isSupport) summary.support += 1;
    if (!entry.gitInitialized) summary.uninitialized += 1;

    return { ...entry, result };
  });

  return {
    rootPath,
    rootEffective,
    rootTrace,
    configIssues,
    entries: classified,
    summary,
  };
}

/**
 * Validate classification configuration, cascade collisions, and discovered topic folders.
 * Support nodes (code `0`) are non-failing.
 */
export function validateDirectory(
  rootPath: string,
  options: ClassifyDirectoryOptions = {}
): ValidateDirectoryReport {
  const report = classifyDirectory(rootPath, options);
  const issues: ClassificationIssue[] = [...report.configIssues, ...report.rootEffective.issues];

  for (const entry of report.entries) {
    for (const issue of entry.effective.issues) {
      if (
        !issues.some(
          (existing) => existing.code === issue.code && existing.message === issue.message
        )
      ) {
        issues.push({ ...issue, path: issue.path ?? entry.relativePath });
      }
    }
    issues.push(...entry.result.issues);
  }

  const hasError = issues.some((i) => i.severity === "error");

  return {
    ...report,
    isValid: !hasError,
    issues,
  };
}

/**
 * Drop exact duplicate issues while keeping the first occurrence (input order is already
 * deterministic). Duplicates arise when the same config-level problem is seen at several levels.
 */
function dedupeIssues(list: ClassificationIssue[]): ClassificationIssue[] {
  const seen = new Set<string>();
  const out: ClassificationIssue[] = [];
  for (const issue of list) {
    const key = JSON.stringify([
      issue.code,
      issue.severity,
      issue.message,
      issue.path ?? "",
      issue.nodeId ?? "",
      issue.candidates ?? [],
    ]);
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(issue);
  }
  return out;
}

/**
 * Read-only visibility preview for migrating topic folders to `targetSchemeId`
 * strictly via the canonical `chimera-lab` pivot (`old -> chimera-lab -> new`).
 * Does not modify files or git state.
 */
export function previewMigration(
  rootPath: string,
  targetSchemeId: string,
  options: WalkTopicOptions = {}
): MigratePreviewReport {
  const report = classifyDirectory(rootPath, options);
  const entries: MigratePreviewEntry[] = [];
  // Aggregate every configuration-level issue (config, root cascade, per-entry cascade) so that
  // invalid mappings or schemes are never hidden from preview output or exit codes.
  const issues: ClassificationIssue[] = dedupeIssues([
    ...report.configIssues,
    ...report.rootEffective.issues,
    ...report.entries.flatMap((entry) => entry.effective.issues),
  ]);
  const destinationSources = new Map<string, string[]>();

  // Per-entry pivots already report unknown destinations; report once when there is nothing to pivot.
  const destinationKnown = Object.prototype.hasOwnProperty.call(
    report.rootEffective.schemes,
    targetSchemeId
  );
  if (report.entries.length === 0 && !destinationKnown) {
    issues.push({
      code: "unknown_scheme",
      severity: "error",
      message: `Unknown destination scheme "${targetSchemeId}". Define it under classification.schemes or use a built-in scheme ID.`,
    });
  }

  for (const entry of report.entries) {
    const token =
      entry.result.matchedNode?.id ?? entry.result.effectiveCode ?? entry.result.parsed.slug;
    const schemesWithActive = entry.effective.activeScheme
      ? { ...entry.effective.schemes, [entry.effective.schemeId]: entry.effective.activeScheme }
      : entry.effective.schemes;
    const transition = resolvePivotTransition(
      token,
      entry.effective.schemeId,
      targetSchemeId,
      schemesWithActive,
      entry.effective.mappings
    );
    entries.push({
      folderName: entry.folderName,
      relativePath: entry.relativePath,
      sourceScheme: entry.effective.schemeId,
      targetScheme: targetSchemeId,
      transition,
    });
    for (const targetId of transition.targetNodeIds) {
      const destKey = `${targetSchemeId}:${targetId}`;
      const list = destinationSources.get(destKey) ?? [];
      list.push(entry.relativePath);
      destinationSources.set(destKey, list);
    }
    for (const issue of transition.issues) {
      issues.push({ ...issue, path: issue.path ?? entry.relativePath });
    }
  }

  // Deterministically emit collision issues when multiple folders map to one destination.
  const sortedDestKeys = [...destinationSources.keys()].sort((a, b) => a.localeCompare(b));
  for (const destKey of sortedDestKeys) {
    const sources = [...(destinationSources.get(destKey) ?? [])].sort((a, b) => a.localeCompare(b));
    if (sources.length > 1) {
      issues.push({
        code: "collision",
        severity: "error",
        message: `Migration destination collision for "${destKey}": multiple folders resolve to this target (${sources.join(", ")}).`,
        candidates: sources,
      });
    }
  }

  return {
    rootPath,
    targetScheme: targetSchemeId,
    entries,
    issues,
  };
}

/**
 * Phase 1 stub for `pattern apply`.
 */
export function applyMigrationStub(): NotImplementedResult {
  return { implemented: false, message: "Not implemented yet" };
}

/**
 * Phase 1 stub for `pattern commit`.
 */
export function commitMigrationStub(): NotImplementedResult {
  return { implemented: false, message: "Not implemented yet" };
}
