/**
 * Badges Resolver
 *
 * Resolves <badges> directives by reading badge definitions from
 * .chimera-lab/config.json and generating shields.io badge markdown.
 *
 * Syntax:
 *   <!-- <badges provider="shields.io" name="my-badge"> --><!-- </badges> -->
 *   <!-- <badges provider="shields.io" name="version,license"> --><!-- </badges> -->
 *   <!-- <badges name="license,stars" style="for-the-badge"> --><!-- </badges> -->
 *
 * Badge definitions are resolved with org → repo precedence: org-level badges
 * provide defaults; repo-level entries with the same `name` override them.
 * Template placeholders ({repo.owner}, {repo.name}, …) in `src` and `href` fields
 * are interpolated using the vars map passed to resolve().
 * Extra directive attributes (e.g. style="for-the-badge") override the config values.
 */

import type { BadgesDirective, BadgeDefinition } from "@chimera-lab/core";
import { getPathResolver } from "./path-resolver.js";
import { SettingsService } from "./settings-service.js";

/**
 * Interpolate `{key}` placeholders in a template string using the provided vars map.
 */
function interpolate(template: string, vars: Record<string, string>): string {
  return template.replace(/\{([^}]+)\}/g, (_, key: string) => vars[key] ?? `{${key}}`);
}

/**
 * Encode a badge text segment for use in the shields.io path.
 * Spaces → underscores, hyphens → -- (shields.io escaping), underscores → __ .
 */
function encodeShieldsSegment(text: string): string {
  return text
    .replace(/_/g, "__")
    .replace(/-/g, "--")
    .replace(/ /g, "_");
}

/**
 * Append a `style` query param to an existing URL string (may already have params).
 */
function appendStyleParam(url: string, style: string): string {
  const sep = url.includes("?") ? "&" : "?";
  return `${url}${sep}style=${encodeURIComponent(style)}`;
}

/**
 * Build the badge image URL from a (possibly overridden) BadgeDefinition and vars.
 */
function buildImageUrl(def: BadgeDefinition, vars: Record<string, string>): string {
  if (def.src) {
    const url = interpolate(def.src, vars);
    return def.style ? appendStyleParam(url, def.style) : url;
  }
  // Computed shields.io /badge/ path — label and message also support {var} placeholders
  const message = encodeShieldsSegment(interpolate(def.message ?? "", vars));
  const color = encodeShieldsSegment(def.color ?? "blue");
  const params = new URLSearchParams();
  if (def.style) params.set("style", def.style);
  const query = params.toString() ? `?${params.toString()}` : "";
  if (def.label) {
    const label = encodeShieldsSegment(interpolate(def.label, vars));
    return `https://img.shields.io/badge/${label}-${message}-${color}${query}`;
  }
  return `https://img.shields.io/badge/${message}-${color}${query}`;
}

/**
 * Build the badge link URL. Prefers `href` (template) over `link` (fixed).
 */
function buildLinkUrl(def: BadgeDefinition, vars: Record<string, string>): string | undefined {
  if (def.href) return interpolate(def.href, vars);
  if (def.link) return def.link;
  return undefined;
}

/**
 * Build the alt text for a badge, interpolating vars.
 */
function buildAlt(def: BadgeDefinition, vars: Record<string, string>): string {
  const raw = def.alt ?? (def.label ? `${def.label} ${def.message ?? ""}`.trim() : (def.message ?? def.name));
  return interpolate(raw, vars);
}

/**
 * Render a single BadgeDefinition as markdown, interpolating vars.
 * With link:    [![alt](url)](link)
 * Without link: ![alt](url)
 */
function renderBadge(def: BadgeDefinition, vars: Record<string, string>): string {
  const url = buildImageUrl(def, vars);
  const alt = buildAlt(def, vars);
  const img = `![${alt}](${url})`;
  const link = buildLinkUrl(def, vars);
  if (link) return `[${img}](${link})`;
  return img;
}

export interface BadgesResolveResult {
  /** Rendered markdown — one badge per entry, joined with a space */
  markdown: string;
  /** Names that had no matching config entry */
  missing: string[];
}

/**
 * Resolves <badges> directives to shields.io badge markdown.
 *
 * Badge definitions are merged from org → repo (repo entries override org entries
 * sharing the same `name`). Directive-level overrides (e.g. style="for-the-badge")
 * are applied last, on top of the merged config definition.
 */
export class BadgesResolver {
  private readonly repoPath: string;
  private readonly settingsService: SettingsService;

  constructor(repoPath: string) {
    this.repoPath = repoPath;
    this.settingsService = new SettingsService(repoPath);
  }

  /**
   * Load merged badge definitions (org defaults + repo overrides).
   */
  private async loadBadgeDefs(): Promise<BadgeDefinition[]> {
    const repoDefs = this.settingsService.loadSettings()?.badges ?? [];

    // Try to load org-level badge definitions for inheritance
    let orgDefs: BadgeDefinition[] = [];
    try {
      const resolver = getPathResolver();
      const orgPath = await resolver.getOrgPath();
      if (orgPath && orgPath !== this.repoPath) {
        orgDefs = new SettingsService(orgPath).loadSettings()?.badges ?? [];
      }
    } catch { /* not inside an org — use repo defs only */ }

    if (orgDefs.length === 0) return repoDefs;
    if (repoDefs.length === 0) return orgDefs;

    // Merge: start with org defs, repo entries override by name
    const merged = new Map<string, BadgeDefinition>(orgDefs.map((b) => [b.name, b]));
    for (const b of repoDefs) merged.set(b.name, b);
    return Array.from(merged.values());
  }

  /**
   * Resolve a BadgesDirective to badge markdown.
   * Returns null when no config is available (directive stays pending).
   * @param directive  Parsed badges directive (may carry overrides).
   * @param vars       Render-time variables for template interpolation.
   */
  async resolve(
    directive: BadgesDirective,
    vars: Record<string, string> = {},
  ): Promise<BadgesResolveResult | null> {
    const badgeDefs = await this.loadBadgeDefs();
    if (badgeDefs.length === 0) return null;

    const names = directive.name
      .split(",")
      .map((n) => n.trim())
      .filter(Boolean);

    const rendered: string[] = [];
    const missing: string[] = [];

    for (const name of names) {
      const def = badgeDefs.find((b) => b.name === name);
      if (def) {
        // Apply directive-level overrides on top of the config definition
        const effective: BadgeDefinition = directive.overrides && Object.keys(directive.overrides).length > 0
          ? { ...def, ...directive.overrides }
          : def;
        rendered.push(renderBadge(effective, vars));
      } else {
        missing.push(name);
      }
    }

    if (rendered.length === 0) return null;

    const markdown =
      directive.layout === "inline"
        ? rendered.join(" ")
        : rendered.join("\\\n");
    return { markdown, missing };
  }
}
