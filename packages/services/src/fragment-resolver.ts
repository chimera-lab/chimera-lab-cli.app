/**
 * Fragment Resolver Service
 *
 * Resolves fragment directives to actual content.
 * Supports local files and remote GitHub files.
 */

import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import {
  type FragmentDirective,
  type FragmentSelectionMode,
  buildGitHubRawUrl,
  getASTParser,
} from "@chimera-lab/core";
import { GitClient } from "./git-client.js";

/**
 * Result of resolving a fragment directive
 */
export interface FragmentResolveResult {
  /** Whether resolution was successful */
  success: boolean;
  /** Resolved content (if successful) */
  content?: string;
  /** Error message (if failed) */
  error?: string;
  /** The directive that was resolved */
  directive: FragmentDirective;
  /** Source type */
  source: "local" | "github" | "submodule" | "cache" | "invalid";
}

/**
 * Fragment Resolver
 *
 * Resolves fragment directives by loading content from local or remote files.
 * Supports anchor extraction for partial content inclusion.
 */
export class FragmentResolver {
  private readonly repoRoot: string;
  private readonly cache = new Map<string, string>();
  private readonly parser = getASTParser();
  private readonly githubToken?: string;
  private readonly gitClient: GitClient;

  constructor(repoRoot: string, options?: { githubToken?: string }) {
    this.repoRoot = repoRoot;
    this.githubToken = options?.githubToken ?? process.env["CHIMERA_LAB_CLI_GITHUB_API"];
    this.gitClient = new GitClient(repoRoot);
  }

  /**
   * Resolve a fragment directive to its content
   */
  async resolve(directive: FragmentDirective): Promise<FragmentResolveResult> {
    const { parsed } = directive;

    try {
      // Get full content
      let fullContent: string;
      let source: "local" | "github" | "submodule" | "cache" | "invalid";

      if (parsed.provider === "local") {
        const result = this.resolveLocal(parsed.path);
        if (!result.success) {
          return { ...result, directive, source: "local" };
        }
        fullContent = result.content!;
        source = "local";
      } else if (parsed.provider === "submodule") {
        const result = await this.resolveSubmodule(directive);
        if (!result.success) {
          return { ...result, directive, source: "submodule" };
        }
        fullContent = result.content!;
        source = "submodule";
      } else if (parsed.provider === "github") {
        const result = await this.resolveGitHub(directive);
        if (!result.success) {
          return { ...result, directive, source: "github" };
        }
        fullContent = result.content!;
        source = result.source;
      } else {
        return {
          success: false,
          error: parsed.parseError ?? `Unsupported provider: ${parsed.provider}`,
          directive,
          source: "invalid",
        };
      }

      // Extract section if anchor is specified
      if (parsed.fragment) {
        const section = this.extractSection(
          fullContent,
          parsed.fragment,
          parsed.mode ?? "section"
        );
        if (section === null) {
          return {
            success: false,
            error: `Anchor not found: #${parsed.fragment}`,
            directive,
            source,
          };
        }
        return { success: true, content: section, directive, source };
      }

      return { success: true, content: fullContent, directive, source };
    } catch (error) {
      return {
        success: false,
        error: `Resolution failed: ${error instanceof Error ? error.message : String(error)}`,
        directive,
        source: "local",
      };
    }
  }

  /**
   * Resolve multiple directives
   */
  async resolveAll(directives: FragmentDirective[]): Promise<FragmentResolveResult[]> {
    return Promise.all(directives.map((d) => this.resolve(d)));
  }

  /**
   * Clear the cache
   */
  clearCache(): void {
    this.cache.clear();
  }

  /**
   * Resolve a local file path
   */
  private resolveLocal(path: string): Omit<FragmentResolveResult, "directive" | "source"> {
    // Resolve relative to repo root
    const absolutePath = path.startsWith("/")
      ? path
      : resolve(this.repoRoot, path);

    if (!existsSync(absolutePath)) {
      return {
        success: false,
        error: `File not found: ${path}`,
      };
    }

    try {
      const content = readFileSync(absolutePath, "utf-8");
      return { success: true, content };
    } catch (error) {
      return {
        success: false,
        error: `Failed to read file: ${error instanceof Error ? error.message : String(error)}`,
      };
    }
  }

  /**
   * Resolve a file from a git submodule
   */
  private async resolveSubmodule(
    directive: FragmentDirective
  ): Promise<Omit<FragmentResolveResult, "directive"> & { source: "submodule" }> {
    const submodules = await this.gitClient.listSubmodules();
    const referencePath = directive.parsed.path;

    const candidates = submodules
      .flatMap((item) => [
        { item, prefix: `${item.path}/` },
        { item, prefix: `${item.name}/` },
      ])
      .filter(({ prefix }) => referencePath === prefix.slice(0, -1) || referencePath.startsWith(prefix))
      .sort((left, right) => right.prefix.length - left.prefix.length);

    const match = candidates[0];
    const submodule = match?.item;

    if (!submodule) {
      return {
        success: false,
        error: `Submodule not found for reference: ${referencePath}`,
        source: "submodule",
      };
    }

    const relativeFilePath = referencePath
      .replace(new RegExp(`^${this.escapeRegExp(submodule.path)}\\/?`), "")
      .replace(new RegExp(`^${this.escapeRegExp(submodule.name)}\\/?`), "");

    if (!relativeFilePath) {
      return {
        success: false,
        error: `Missing file path for submodule reference: ${referencePath}`,
        source: "submodule",
      };
    }

    const absolutePath = resolve(this.repoRoot, submodule.path, relativeFilePath);
    if (!existsSync(absolutePath)) {
      return {
        success: false,
        error: `File not found in submodule ${submodule.name}: ${relativeFilePath}`,
        source: "submodule",
      };
    }

    try {
      const content = readFileSync(absolutePath, "utf-8");
      return {
        success: true,
        content,
        source: "submodule",
      };
    } catch (error) {
      return {
        success: false,
        error: `Failed to read submodule file: ${error instanceof Error ? error.message : String(error)}`,
        source: "submodule",
      };
    }
  }

  private escapeRegExp(value: string): string {
    return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  }

  /**
   * Resolve a GitHub file
   */
  private async resolveGitHub(
    directive: FragmentDirective
  ): Promise<Omit<FragmentResolveResult, "directive"> & { source: "github" | "cache" }> {
    const url = buildGitHubRawUrl(directive.parsed);
    if (!url) {
      return {
        success: false,
        error: "Invalid GitHub URL",
        source: "github",
      };
    }

    // Check cache
    if (this.cache.has(url)) {
      return {
        success: true,
        content: this.cache.get(url)!,
        source: "cache",
      };
    }

    try {
      const headers: Record<string, string> = {
        "Accept": "text/plain",
        "User-Agent": "chimera-lab-cli",
      };

      if (this.githubToken) {
        headers["Authorization"] = `Bearer ${this.githubToken}`;
      }

      const response = await fetch(url, { headers });

      if (!response.ok) {
        return {
          success: false,
          error: `GitHub fetch failed: ${response.status} ${response.statusText}`,
          source: "github",
        };
      }

      const content = await response.text();
      this.cache.set(url, content);

      return { success: true, content, source: "github" };
    } catch (error) {
      return {
        success: false,
        error: `GitHub fetch failed: ${error instanceof Error ? error.message : String(error)}`,
        source: "github",
      };
    }
  }

  /**
   * Extract a section from markdown content based on anchor
   * Returns content from the anchor header to the next header of same or higher level
   */
  private extractSection(
    content: string,
    anchor: string,
    mode: FragmentSelectionMode
  ): string | null {
    const document = this.parser.parseDocument(content);
    const headers = document.headers;

    // Find header matching anchor (slug)
    const targetIndex = headers.findIndex((h) => h.slug === anchor);
    if (targetIndex === -1) {
      // Try case-insensitive match
      const lowerAnchor = anchor.toLowerCase();
      const altIndex = headers.findIndex(
        (h) => h.slug.toLowerCase() === lowerAnchor
      );
      if (altIndex === -1) {
        return null;
      }
      return this.extractSectionContent(content, headers, altIndex, mode);
    }

    return this.extractSectionContent(content, headers, targetIndex, mode);
  }

  /**
   * Extract section content between headers
   */
  private extractSectionContent(
    content: string,
    headers: Array<{ line: number; level: number }>,
    targetIndex: number,
    mode: FragmentSelectionMode
  ): string {
    const lines = content.split("\n");
    const targetHeader = headers[targetIndex]!;
    const startLine = targetHeader.line - 1; // 0-indexed

    // Find end line (next header of same or higher level)
    let endLine = lines.length;
    for (let i = targetIndex + 1; i < headers.length; i++) {
      if (headers[i]!.level <= targetHeader.level) {
        endLine = headers[i]!.line - 1; // Line before next header
        break;
      }
    }

    if (mode === "header") {
      return lines[startLine]!.trimEnd();
    }

    if (mode === "content") {
      return lines
        .slice(startLine + 1, endLine)
        .join("\n")
        .replace(/^\n+/, "")
        .trimEnd();
    }

    // section mode: include header + body
    return lines.slice(startLine, endLine).join("\n").trimEnd();
  }
}

/**
 * Create Fragment resolver for a repository
 */
export function createFragmentResolver(
  repoRoot: string,
  options?: { githubToken?: string }
): FragmentResolver {
  return new FragmentResolver(repoRoot, options);
}

/**
 * Extract a named fragment (anchor section) from markdown content.
 *
 * @param content  Full markdown string
 * @param anchor   Heading slug to search for (e.g. "overview")
 * @param mode     "content" returns body only; "section" includes the heading
 * @returns        Extracted text, or null if anchor not found
 */
export function extractMarkdownFragment(
  content: string,
  anchor: string,
  mode: FragmentSelectionMode = "content"
): string | null {
  const parser = getASTParser();
  const document = parser.parseDocument(content);
  const headers = document.headers;

  let targetIndex = headers.findIndex((h) => h.slug === anchor);
  if (targetIndex === -1) {
    const lower = anchor.toLowerCase();
    targetIndex = headers.findIndex((h) => h.slug.toLowerCase() === lower);
  }
  if (targetIndex === -1) return null;

  const lines = content.split("\n");
  const targetHeader = headers[targetIndex]!;
  const startLine = targetHeader.line - 1; // 0-indexed

  let endLine = lines.length;
  for (let i = targetIndex + 1; i < headers.length; i++) {
    if (headers[i]!.level <= targetHeader.level) {
      endLine = headers[i]!.line - 1;
      break;
    }
  }

  if (mode === "header") {
    return lines[startLine]!.trimEnd();
  }

  if (mode === "content") {
    return lines
      .slice(startLine + 1, endLine)
      .join("\n")
      .replace(/^\n+/, "")
      .trimEnd();
  }

  // section
  return lines.slice(startLine, endLine).join("\n").trimEnd();
}
