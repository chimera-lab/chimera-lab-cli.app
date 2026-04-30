/**
 * VarResolver
 *
 * Encapsulates all template variable resolution logic. Accepts pre-resolved
 * dependencies (config, metadata, remote URL) and produces a flat
 * Record<string,string> map with last-write-wins semantics.
 *
 * Resolution order:
 *  1. Basename defaults (org.name, repo.name, org.year)
 *  2. Repo meta typed fields (repo.name, repo.type)
 *  3. Repo meta description (repo.description)
 *  4. Repo meta tags (repo.tagline)
 *  5. Org passthrough in repo meta (org.name via meta["org"]["name"])
 *  6. Org meta.json (org.name from orgMeta, only when still basename)
 *  7. Config org identity (org.name, org.slogan from orgSettings then repoSettings)
 *  8. Git remote (repo.remote, repo.owner, repo.url)
 *  9. effective.vars (var.<key> + bare dotted passthrough)
 */

import { basename } from "node:path";
import { type RepoMetadata, varsToRecord } from "@chimera-lab/core";
import { type ResolvedConfig } from "./config-resolver.js";

/**
 * Parse a GitHub remote URL (SSH or HTTPS) into its owner/repo parts.
 * Strips the trailing `.git` suffix and ignores any trailing slash.
 * Returns `null` when the URL is not a recognisable GitHub remote.
 */
export function parseGitHubRemote(url: string): { owner: string; repo: string } | null {
  const match = url.match(
    /^(?:git@github\.com:|https?:\/\/github\.com\/)([^/]+)\/(.+?)(?:\.git)?\/?$/i
  );
  if (!match) return null;
  return { owner: match[1]!, repo: match[2]! };
}

/**
 * Callback signature for missing-metadata warnings.
 * Matches the `warnMissingMetadata` signature in the CLI package.
 */
export type WarnCallback = (field: string, options?: { source?: string }) => void;

/**
 * Resolves all template variables for a repository render pass.
 *
 * The caller is responsible for loading `resolvedConfig`, `meta`, `orgMeta`,
 * and `remoteUrl` before constructing a `VarResolver`. This keeps `resolve()`
 * synchronous and purely functional, making it easy to test.
 */
export class VarResolver {
  constructor(
    private readonly repoPath: string,
    private readonly resolvedConfig: ResolvedConfig,
    private readonly meta: RepoMetadata | null,
    private readonly orgMeta: RepoMetadata | null,
    private readonly remoteUrl: string | null,
    private readonly onWarn?: WarnCallback,
  ) {}

  resolve(): Record<string, string> {
    const vars: Record<string, string> = {};
    const { resolvedConfig, meta, orgMeta, repoPath, remoteUrl } = this;
    const orgPath = resolvedConfig.orgPath;

    // ── Step 1: Basename defaults ────────────────────────────────────────────
    vars["org.name"] = orgPath ? basename(orgPath) : basename(repoPath);
    vars["repo.name"] = basename(repoPath);

    const metaAny = meta as Record<string, unknown> | null;
    const createdAt = metaAny?.["createdAt"];
    const foundedYear =
      typeof createdAt === "string" && createdAt.length > 0
        ? new Date(createdAt).getFullYear()
        : NaN;
    vars["org.year"] = String(Number.isFinite(foundedYear) ? foundedYear : new Date().getFullYear());

    // ── Step 2: Repo meta typed fields ───────────────────────────────────────
    if (meta?.repo?.name) {
      vars["repo.name"] = meta.repo.name;
    }
    if (meta?.repo?.type) {
      vars["repo.type"] = meta.repo.type;
    }

    // ── Step 3: Repo meta description ────────────────────────────────────────
    if (typeof meta?.description === "string") {
      const description = meta.description.trim();
      if (description.length > 0) {
        vars["repo.description"] = description;
      } else {
        this.onWarn?.("description", { source: "rendering" });
      }
    } else {
      this.onWarn?.("description", { source: "rendering" });
    }

    // ── Step 4: Repo meta tags ────────────────────────────────────────────────
    if (Array.isArray(meta?.tags) && meta.tags.length > 0) {
      const tagline = meta.tags.slice(0, 3).join(" · ");
      if (tagline.length > 0) {
        vars["repo.tagline"] = tagline;
      }
    } else {
      this.onWarn?.("tags", { source: "rendering" });
    }

    // ── Step 5: Org passthrough in repo meta ─────────────────────────────────
    const metaRaw = meta as Record<string, unknown> | null;
    const orgInMeta = metaRaw?.["org"] as Record<string, unknown> | undefined;
    if (typeof orgInMeta?.["name"] === "string") {
      vars["org.name"] = orgInMeta["name"];
    }

    // ── Step 6: Org meta.json (only when still basename of orgPath) ───────────
    if (orgPath && vars["org.name"] === basename(orgPath)) {
      const orgMetaRaw = orgMeta as Record<string, unknown> | null;
      const orgNameFromMeta = (orgMetaRaw?.["org"] as Record<string, unknown> | undefined)?.["name"];
      if (typeof orgNameFromMeta === "string") {
        vars["org.name"] = orgNameFromMeta;
      }
    }

    // ── Step 7: Config org identity ───────────────────────────────────────────
    const { orgSettings, repoSettings } = resolvedConfig;
    if (typeof orgSettings?.org?.name === "string") vars["org.name"] = orgSettings.org.name;
    if (typeof orgSettings?.org?.slogan === "string") vars["org.slogan"] = orgSettings.org.slogan;
    if (typeof repoSettings?.org?.name === "string") vars["org.name"] = repoSettings.org.name;
    if (typeof repoSettings?.org?.slogan === "string") vars["org.slogan"] = repoSettings.org.slogan;

    // ── Step 8: Git remote ────────────────────────────────────────────────────
    if (remoteUrl) {
      vars["repo.remote"] = remoteUrl;
      const parsed = parseGitHubRemote(remoteUrl);
      if (parsed) {
        vars["repo.owner"] = parsed.owner;
        vars["repo.url"] = `https://github.com/${parsed.owner}/${parsed.repo}`;
      }
    }

    // ── Step 9: effective.vars (single loop) ──────────────────────────────────
    const effectiveVars = varsToRecord(resolvedConfig.effective.vars ?? []);
    for (const [key, value] of Object.entries(effectiveVars)) {
      if (value !== null && value !== undefined) {
        vars[`var.${key}`] = String(value);
        if (key.includes(".")) {
          vars[key] = String(value);
        }
      }
    }

    return vars;
  }
}
