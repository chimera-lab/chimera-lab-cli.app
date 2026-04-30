/**
 * Badges Resolver
 *
 * Resolves <badges> directives by reading badge definitions from
 * .chimera-lab/config.json and generating shields.io badge markdown.
 *
 * Syntax:
 *   <!-- <badges provider="shields.io" name="my-badge"> --><!-- </badges> -->
 *   <!-- <badges provider="shields.io" name="version,license"> --><!-- </badges> -->
 */

import type { BadgesDirective, BadgeDefinition } from "@chimera-lab/core";
import { SettingsService } from "./settings-service.js";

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
 * Build a shields.io badge URL from a BadgeDefinition.
 * Format: https://img.shields.io/badge/{label}-{message}-{color}?style={style}
 * If label is empty: https://img.shields.io/badge/{message}-{color}?style={style}
 */
function buildShieldsUrl(def: BadgeDefinition): string {
  const message = encodeShieldsSegment(def.message);
  const color = encodeShieldsSegment(def.color ?? "blue");
  const params = new URLSearchParams();
  if (def.style) params.set("style", def.style);
  const query = params.toString() ? `?${params.toString()}` : "";

  if (def.label) {
    const label = encodeShieldsSegment(def.label);
    return `https://img.shields.io/badge/${label}-${message}-${color}${query}`;
  }
  return `https://img.shields.io/badge/${message}-${color}${query}`;
}

/**
 * Build the alt text for a badge.
 * Uses explicit alt if set, otherwise "{label} {message}" or just "{message}".
 */
function buildAlt(def: BadgeDefinition): string {
  if (def.alt) return def.alt;
  return def.label ? `${def.label} ${def.message}` : def.message;
}

/**
 * Render a single BadgeDefinition as markdown.
 * With link:    [![alt](url)](link)
 * Without link: ![alt](url)
 */
function renderBadge(def: BadgeDefinition): string {
  const url = buildShieldsUrl(def);
  const alt = buildAlt(def);
  const img = `![${alt}](${url})`;
  if (def.link) return `[${img}](${def.link})`;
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
 */
export class BadgesResolver {
  private readonly settingsService: SettingsService;

  constructor(repoPath: string) {
    this.settingsService = new SettingsService(repoPath);
  }

  /**
   * Resolve a BadgesDirective to badge markdown.
   * Returns null when no config is available (directive stays pending).
   * Returns a result with missing[] when some names are not found.
   */
  resolve(directive: BadgesDirective): BadgesResolveResult | null {
    const settings = this.settingsService.loadSettings();
    const badgeDefs = settings?.badges;

    if (!badgeDefs || badgeDefs.length === 0) return null;

    const names = directive.name
      .split(",")
      .map((n) => n.trim())
      .filter(Boolean);

    const rendered: string[] = [];
    const missing: string[] = [];

    for (const name of names) {
      const def = badgeDefs.find((b) => b.name === name);
      if (def) {
        rendered.push(renderBadge(def));
      } else {
        missing.push(name);
      }
    }

    if (rendered.length === 0) return null;

    return { markdown: rendered.join(" "), missing };
  }
}
