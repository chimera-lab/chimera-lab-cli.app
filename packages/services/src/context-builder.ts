/**
 * Context Builder Service
 *
 * Builds context for LLM directives by resolving "#" references.
 *
 * Supported references:
 * - #codebase - Project structure and key files
 * - #file.md - Full file content
 * - #file.md#section - Specific section from file
 */

import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, extname } from "node:path";
import { type LLMDirective, getASTParser } from "@chimera-lab/core";

/**
 * A reference found in an LLM prompt
 */
export interface PromptReference {
  /** Original reference text (e.g., "#README.md") */
  raw: string;
  /** Type of reference */
  type: "codebase" | "file" | "section";
  /** File path (if applicable) */
  file?: string;
  /** Section anchor (if applicable) */
  section?: string;
}

/**
 * Resolved context item
 */
export interface ContextItem {
  /** Reference that was resolved */
  reference: PromptReference;
  /** Whether resolution was successful */
  success: boolean;
  /** Resolved content */
  content?: string;
  /** Error message (if failed) */
  error?: string;
}

/**
 * Full LLM context
 */
export interface LLMContext {
  /** Original directive */
  directive: LLMDirective;
  /** Original prompt text */
  prompt: string;
  /** Parsed references from prompt */
  references: PromptReference[];
  /** Resolved context items */
  context: ContextItem[];
  /** Combined context as single string */
  combinedContext: string;
}

// Pattern for finding references in prompts
const REFERENCE_PATTERN = /#([a-zA-Z0-9_\-./]+(?:#[a-zA-Z0-9_\-]+)?)/g;

/**
 * Context Builder
 *
 * Parses LLM prompts for references and resolves them to content.
 */
export class ContextBuilder {
  private readonly repoRoot: string;
  private readonly parser = getASTParser();

  constructor(repoRoot: string) {
    this.repoRoot = repoRoot;
  }

  /**
   * Build codebase context only (project structure + key files).
   * Returns the combined context string for use in batch prompts.
   */
  buildCodebaseContext(): string {
    const fakeRef: PromptReference = { raw: "#codebase", type: "codebase" };
    const item = this.resolveCodebase(fakeRef);
    return item.success ? (item.content ?? "") : "";
  }

  /**
   * Build context for an LLM directive
   */
  buildContext(directive: LLMDirective): LLMContext {
    const references = this.parseReferences(directive.prompt);
    const context = references.map((ref) => this.resolveReference(ref));
    const combinedContext = this.combineContext(context);

    return {
      directive,
      prompt: directive.prompt,
      references,
      context,
      combinedContext,
    };
  }

  /**
   * Parse references from prompt text
   */
  parseReferences(prompt: string): PromptReference[] {
    const references: PromptReference[] = [];
    const seen = new Set<string>();

    REFERENCE_PATTERN.lastIndex = 0;
    let match;

    while ((match = REFERENCE_PATTERN.exec(prompt)) !== null) {
      const raw = match[0]!;
      const ref = match[1]!;

      // Skip duplicates
      if (seen.has(raw)) continue;
      seen.add(raw);

      // Parse reference type
      if (ref === "codebase") {
        references.push({ raw, type: "codebase" });
      } else if (ref.includes("#")) {
        // File with section: #file.md#section
        const [file, section] = ref.split("#");
        references.push({
          raw,
          type: "section",
          file: file!,
          section: section!,
        });
      } else {
        // Just file: #file.md
        references.push({ raw, type: "file", file: ref });
      }
    }

    return references;
  }

  /**
   * Resolve a single reference
   */
  resolveReference(reference: PromptReference): ContextItem {
    try {
      switch (reference.type) {
        case "codebase":
          return this.resolveCodebase(reference);
        case "file":
          return this.resolveFile(reference);
        case "section":
          return this.resolveSection(reference);
        default:
          return {
            reference,
            success: false,
            error: `Unknown reference type`,
          };
      }
    } catch (error) {
      return {
        reference,
        success: false,
        error: `Resolution failed: ${error instanceof Error ? error.message : String(error)}`,
      };
    }
  }

  /**
   * Resolve #codebase reference
   */
  private resolveCodebase(reference: PromptReference): ContextItem {
    const structure = this.buildProjectStructure();
    const keyFiles = this.getKeyFileContents();

    const content = [
      "## Project Structure\n",
      "```",
      structure,
      "```",
      "",
      "## Key Files\n",
      ...keyFiles,
    ].join("\n");

    return { reference, success: true, content };
  }

  /**
   * Resolve #file reference
   */
  private resolveFile(reference: PromptReference): ContextItem {
    const filePath = join(this.repoRoot, reference.file!);

    if (!existsSync(filePath)) {
      return {
        reference,
        success: false,
        error: `File not found: ${reference.file}`,
      };
    }

    try {
      const content = readFileSync(filePath, "utf-8");
      return {
        reference,
        success: true,
        content: `### ${reference.file}\n\n${content}`,
      };
    } catch (error) {
      return {
        reference,
        success: false,
        error: `Failed to read file: ${error instanceof Error ? error.message : String(error)}`,
      };
    }
  }

  /**
   * Resolve #file#section reference
   */
  private resolveSection(reference: PromptReference): ContextItem {
    const filePath = join(this.repoRoot, reference.file!);

    if (!existsSync(filePath)) {
      return {
        reference,
        success: false,
        error: `File not found: ${reference.file}`,
      };
    }

    try {
      const content = readFileSync(filePath, "utf-8");
      const section = this.extractSection(content, reference.section!);

      if (section === null) {
        return {
          reference,
          success: false,
          error: `Section not found: ${reference.section} in ${reference.file}`,
        };
      }

      return {
        reference,
        success: true,
        content: `### ${reference.file}#${reference.section}\n\n${section}`,
      };
    } catch (error) {
      return {
        reference,
        success: false,
        error: `Failed to read file: ${error instanceof Error ? error.message : String(error)}`,
      };
    }
  }

  /**
   * Build project structure tree
   */
  private buildProjectStructure(maxDepth = 3): string {
    const lines: string[] = [];
    this.walkDir(this.repoRoot, "", 0, maxDepth, lines);
    return lines.join("\n");
  }

  /**
   * Walk directory recursively
   */
  private walkDir(
    dir: string,
    prefix: string,
    depth: number,
    maxDepth: number,
    lines: string[]
  ): void {
    if (depth >= maxDepth) return;

    const entries = readdirSync(dir).filter(
      (e) => !e.startsWith(".") && e !== "node_modules" && e !== "dist"
    );

    for (let i = 0; i < entries.length; i++) {
      const entry = entries[i]!;
      const entryPath = join(dir, entry);
      const isLast = i === entries.length - 1;
      const connector = isLast ? "└── " : "├── ";
      const childPrefix = isLast ? "    " : "│   ";

      const stat = statSync(entryPath);
      if (stat.isDirectory()) {
        lines.push(`${prefix}${connector}${entry}/`);
        this.walkDir(entryPath, prefix + childPrefix, depth + 1, maxDepth, lines);
      } else {
        lines.push(`${prefix}${connector}${entry}`);
      }
    }
  }

  /**
   * Get key file contents (README, package.json, etc.)
   */
  private getKeyFileContents(): string[] {
    const keyFiles = ["README.md", "package.json"];
    const contents: string[] = [];

    for (const file of keyFiles) {
      const filePath = join(this.repoRoot, file);
      if (existsSync(filePath)) {
        try {
          const content = readFileSync(filePath, "utf-8");
          const ext = extname(file).slice(1) || "text";
          contents.push(`### ${file}\n\n\`\`\`${ext}\n${content}\n\`\`\`\n`);
        } catch {
          // Skip files that can't be read
        }
      }
    }

    return contents;
  }

  /**
   * Extract section from markdown
   */
  private extractSection(content: string, anchor: string): string | null {
    const document = this.parser.parseDocument(content);
    const headers = document.headers;

    // Find header matching anchor
    const targetIndex = headers.findIndex(
      (h) => h.slug === anchor || h.slug.toLowerCase() === anchor.toLowerCase()
    );

    if (targetIndex === -1) {
      return null;
    }

    const lines = content.split("\n");
    const targetHeader = headers[targetIndex]!;
    const startLine = targetHeader.line - 1;

    // Find end line
    let endLine = lines.length;
    for (let i = targetIndex + 1; i < headers.length; i++) {
      if (headers[i]!.level <= targetHeader.level) {
        endLine = headers[i]!.line - 1;
        break;
      }
    }

    return lines.slice(startLine, endLine).join("\n").trimEnd();
  }

  /**
   * Combine all context items into single string
   */
  private combineContext(items: ContextItem[]): string {
    const successful = items.filter((i) => i.success);
    if (successful.length === 0) {
      return "";
    }

    return successful.map((i) => i.content).join("\n\n---\n\n");
  }
}

/**
 * Create Context builder for a repository
 */
export function createContextBuilder(repoRoot: string): ContextBuilder {
  return new ContextBuilder(repoRoot);
}
