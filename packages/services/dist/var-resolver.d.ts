/**
 * @module var-resolver
 *
 * ## VarResolver
 *
 * Encapsulates all template variable resolution logic for a repository render
 * pass. Accepts pre-resolved dependencies (config, metadata, remote URL) and
 * produces a flat `Record<string, string>` map with last-write-wins semantics.
 *
 * ### Constructor params
 *
 * | Param            | Type                    | Description                                      |
 * | ---------------- | ----------------------- | ------------------------------------------------ |
 * | `repoPath`       | `string`                | Absolute path to the target repository           |
 * | `resolvedConfig` | `ResolvedConfig`        | Output of `ConfigResolver.resolve()`             |
 * | `meta`           | `RepoMetadata \| null`   | Parsed `meta.json` for the repository            |
 * | `orgMeta`        | `RepoMetadata \| null`   | Parsed `meta.json` for the parent organisation   |
 * | `remoteUrl`      | `string \| null`         | Git remote URL (`origin`), or `null` if absent   |
 * | `onWarn`         | `WarnCallback?`         | Optional callback for missing-metadata warnings  |
 *
 * ### 9-step resolution chain
 *
 * Each step overwrites any value set by earlier steps (last-write-wins):
 *
 *  1. **Basename defaults** — `org.name`, `repo.name`, `org.year` from directory names / `createdAt`
 *  2. **Repo meta typed fields** — `repo.name`, `repo.type` from `meta.json`
 *  3. **Repo meta description** — `repo.description`; emits `onWarn` when missing
 *  4. **Repo meta tags** — `repo.tagline` (first 3 tags joined with ` · `); emits `onWarn` when missing
 *  5. **Org passthrough in repo meta** — `org.name` via `meta["org"]["name"]`
 *  6. **Org meta.json** — `org.name` from org-level `meta.json` (only when still a basename)
 *  7. **Config org identity** — `org.name`, `org.slogan` from `orgSettings` then `repoSettings`
 *  8. **Git remote** — `repo.remote`, `repo.owner`, `repo.url` parsed from the remote URL
 *  9. **effective.vars** — `var.<key>` for every entry; bare dotted keys (e.g. `org.foo`) also written directly
 *
 * ### Usage example
 *
 * ```ts
 * const resolver = new VarResolver(
 *   repoPath,
 *   await configResolver.resolve(),
 *   await loadMeta(repoPath),
 *   await loadMeta(orgPath),
 *   await getRemoteUrl(repoPath),
 *   (field) => console.warn(`Missing metadata: ${field}`),
 * );
 *
 * const vars = resolver.resolve();
 * // { "org.name": "chimera-lab", "repo.name": "my-repo", "var.foo": "bar", ... }
 * ```
 */
import { type RepoMetadata } from "@chimera-lab/core";
import { type ResolvedConfig } from "./config-resolver.js";
/**
 * Parse a GitHub remote URL (SSH or HTTPS) into its owner/repo parts.
 * Strips the trailing `.git` suffix and ignores any trailing slash.
 * Returns `null` when the URL is not a recognisable GitHub remote.
 */
export declare function parseGitHubRemote(url: string): {
    owner: string;
    repo: string;
} | null;
/**
 * Callback signature for missing-metadata warnings.
 * Matches the `warnMissingMetadata` signature in the CLI package.
 */
export type WarnCallback = (field: string, options?: {
    source?: string;
}) => void;
/**
 * Resolves all template variables for a repository render pass.
 *
 * The caller is responsible for loading `resolvedConfig`, `meta`, `orgMeta`,
 * and `remoteUrl` before constructing a `VarResolver`. This keeps `resolve()`
 * synchronous and purely functional, making it easy to test.
 */
export declare class VarResolver {
    private readonly repoPath;
    private readonly resolvedConfig;
    private readonly meta;
    private readonly orgMeta;
    private readonly remoteUrl;
    private readonly onWarn?;
    constructor(repoPath: string, resolvedConfig: ResolvedConfig, meta: RepoMetadata | null, orgMeta: RepoMetadata | null, remoteUrl: string | null, onWarn?: WarnCallback | undefined);
    resolve(): Record<string, string>;
}
//# sourceMappingURL=var-resolver.d.ts.map