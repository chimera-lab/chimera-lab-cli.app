/**
 * Template Directives Parser
 *
 * Parse inline directives for template processing.
 *
 * Supported formats:
 * - `<!-- fragment<url> -->` - Include content from another file
 * - `<!-- fragment<submodule@name/path/to/file.md#section> -->` - Include content from a submodule file
 * - `<!-- fragment<submodule.content@name/path/to/file.md#section> -->` - Include section content without header
 * - `<!-- fragment<file.header@./path/to/file.md#section> -->` - Include only section header
 * - `<!-- llm<prompt> -->` - AI-generated content placeholder
 * - `<!-- i18n<locale.file.key> -->` - Internationalized content from JSON
 */

export type FragmentSelectionMode = "section" | "content" | "header";

/**
 * Fragment directive for including external content
 */
export interface FragmentDirective {
  type: "fragment";
  /** Full URL or path to the source */
  source: string;
  /** Parsed URL components */
  parsed: {
    /** Hosting provider (github, gitlab, bitbucket, local, submodule, invalid) */
    provider: "github" | "gitlab" | "bitbucket" | "local" | "submodule" | "invalid";
    /** Owner/org name */
    owner?: string;
    /** Repository name */
    repo?: string;
    /** Submodule name or path */
    submodule?: string;
    /** Branch or ref */
    ref?: string;
    /** File path within repo */
    path: string;
    /** Fragment/anchor identifier */
    fragment?: string;
    /** Which part of an anchored section to include */
    mode?: FragmentSelectionMode;
    /** Parse validation error for invalid directives */
    parseError?: string;
  };
  /** Line number where directive appears */
  line: number;
  /** Full match text */
  raw: string;
}

/**
 * AI/LLM directive for generated content
 * Format: <!-- llm<prompt> --> or <!-- llm<prompt;applied> -->
 */
export interface LLMDirective {
  type: "llm";
  /** Prompt text */
  prompt: string;
  /** Whether this directive has been applied */
  applied: boolean;
  /** Line number where directive appears */
  line: number;
  /** Full match text */
  raw: string;
}

/**
 * Internationalization directive for localized content
 * Format: <!-- i18n<locale.file.key.subkey> -->
 * Resolves to: docs/lang/{locale}/{file}.json -> {key.subkey}
 */
export interface I18nDirective {
  type: "i18n";
  /** Full reference string (e.g., "pt.global.introduction") */
  reference: string;
  /** Parsed reference components */
  parsed: {
    /** Locale code (e.g., "pt", "en", "es") */
    locale: string;
    /** JSON file name without extension (e.g., "global") */
    file: string;
    /** Key path within JSON (e.g., "introduction" or "section.title") */
    key: string;
  };
  /** Resolved file path (e.g., "docs/lang/pt/global.json") */
  filePath: string;
  /** Line number where directive appears */
  line: number;
  /** Full match text */
  raw: string;
}

/**
 * CMR CLI directive for embedding CLI command output
 * Format: <!-- cmr:<command.subcommand[params]> -->
 * Examples:
 *   <!-- cmr:<project.list> -->
 *   <!-- cmr:<org.stats> -->
 *   <!-- cmr:<org.list[suffix=app]> -->
 */
export interface CmrDirective {
  type: "cmr";
  /** Full command string (e.g., "project.list", "org.list[suffix=app]") */
  command: string;
  /** Parsed command parts */
  parsed: {
    /** Command group (e.g., "org", "project") */
    group: string;
    /** Subcommand (e.g., "list", "stats", "tree") */
    subcommand: string;
    /** Optional parameters (e.g., { suffix: "app" }) */
    params: Record<string, string>;
  };
  /** Whether content has already been generated */
  applied: boolean;
  /** Line number where directive appears */
  line: number;
  /** Full match text */
  raw: string;
}

/**
 * TOC directive for auto-generated table of contents
 * Format: <!-- toc --> or <!-- toc;applied -->
 */
export interface TocDirective {
  type: "toc";
  /** Whether content has already been generated */
  applied: boolean;
  /** Line number where directive appears */
  line: number;
  /** Full match text */
  raw: string;
}

/**
 * Union of all template directives
 */
export type TemplateDirective = FragmentDirective | LLMDirective | I18nDirective | CmrDirective | TocDirective;

// Pattern: <!-- fragment<url> -->
const FRAGMENT_PATTERN = /<!--\s*fragment<([^>]+)>\s*-->/g;

// Pattern: <!-- llm<prompt> --> or <!-- llm<prompt;applied> -->
const LLM_PATTERN = /<!--\s*llm<([^;>]+)(;applied)?>\s*-->/g;

// Pattern: <!-- i18n<locale.file.key> -->
const I18N_PATTERN = /<!--\s*i18n<([^>]+)>\s*-->/g;

// Pattern: <!-- cmr:<command> --> or <!-- cmr:<command[params]> --> or <!-- cmr:<command;applied> -->
const CMR_PATTERN = /<!--\s*cmr:<([^;>]+)(;applied)?>\s*-->/g;

// Pattern: <!-- toc --> or <!-- toc;applied -->
const TOC_PATTERN = /<!--\s*toc(;applied)?\s*-->/g;

/**
 * Parse a GitHub-style URL
 * Format: github@owner/repo/blob/branch/path#fragment
 */
function parseGitHubUrl(url: string): FragmentDirective["parsed"] | null {
  // github@owner/repo/blob/branch/path#fragment
  const ghMatch = url.match(
    /^github@([^/]+)\/([^/]+)\/blob\/([^/]+)\/(.+?)(?:#(.+))?$/
  );
  if (ghMatch) {
    const [, owner, repo, ref, path, fragment] = ghMatch;
    return {
      provider: "github",
      owner,
      repo,
      ref,
      path: path!,
      fragment,
    };
  }

  // https://github.com/owner/repo/blob/branch/path#fragment
  const httpsMatch = url.match(
    /^https?:\/\/github\.com\/([^/]+)\/([^/]+)\/blob\/([^/]+)\/(.+?)(?:#(.+))?$/
  );
  if (httpsMatch) {
    const [, owner, repo, ref, path, fragment] = httpsMatch;
    return {
      provider: "github",
      owner,
      repo,
      ref,
      path: path!,
      fragment,
    };
  }

  return null;
}

/**
 * Parse a submodule reference
 * Format: submodule@name/path/to/file#fragment
 *
 * The resolver determines the actual submodule boundary by matching the
 * longest configured submodule name or path prefix.
 */
function parseSubmodulePath(url: string): FragmentDirective["parsed"] | null {
  const match = url.match(/^submodule(?:\.(section|content|header))?@(.+?)(?:#(.+))?$/);
  if (!match) {
    return null;
  }

  const [, mode, path, fragment] = match;
  return {
    provider: "submodule",
    path: path!,
    fragment,
    mode: (mode as FragmentSelectionMode | undefined) ?? "section",
  };
}

/**
 * Parse a local file path
 */
function parseLocalPath(url: string): FragmentDirective["parsed"] | null {
  // file.mode@./path/to/file#fragment or local.mode@./path/to/file#fragment
  const typedMatch = url.match(
    /^(?:file|local)(?:\.(section|content|header))?@(\.?\/[^#]+)(?:#(.+))?$/
  );
  if (typedMatch) {
    const [, mode, path, fragment] = typedMatch;
    return {
      provider: "local",
      path: path!,
      fragment,
      mode: (mode as FragmentSelectionMode | undefined) ?? "section",
    };
  }

  // ./path/to/file#fragment or /path/to/file#fragment
  const match = url.match(/^(\.?\/[^#]+)(?:#(.+))?$/);
  if (match) {
    const [, path, fragment] = match;
    return {
      provider: "local",
      path: path!,
      fragment,
      mode: "section",
    };
  }
  return null;
}

/**
 * Parse a fragment source URL
 */
function parseFragmentSource(
  source: string
): FragmentDirective["parsed"] | null {
  // Try explicit submodule format first
  const submoduleParsed = parseSubmodulePath(source);
  if (submoduleParsed) return submoduleParsed;

  // Try GitHub format first
  const ghParsed = parseGitHubUrl(source);
  if (ghParsed) return ghParsed;

  // If it looks like GitHub but does not match required format,
  // keep it explicit instead of falling back to local path.
  if (source.startsWith("github@") || source.startsWith("https://github.com/") || source.startsWith("http://github.com/")) {
    return {
      provider: "invalid",
      path: source,
      parseError: "Invalid GitHub fragment format. Use github@owner/repo/blob/branch/path#anchor or https://github.com/owner/repo/blob/branch/path#anchor",
    };
  }

  // Try local path
  const localParsed = parseLocalPath(source);
  if (localParsed) return localParsed;

  // Unknown format - treat as local path
  return {
    provider: "local",
    path: source,
  };
}

/**
 * Parse an i18n reference string
 * Format: locale.file.key or locale.file.key.subkey.etc
 * Example: pt.global.introduction -> { locale: "pt", file: "global", key: "introduction" }
 * Example: en.commands.docs.description -> { locale: "en", file: "commands", key: "docs.description" }
 */
/**
 * Parse a cmr command string
 * Format: group.subcommand or group.subcommand[key=value,key2=value2]
 */
function parseCmrCommand(command: string): CmrDirective["parsed"] {
  const bracketMatch = command.match(/^([^[]+)(?:\[([^\]]*)\])?$/);
  const dotCommand = bracketMatch?.[1] ?? command;
  const paramStr = bracketMatch?.[2];

  const parts = dotCommand.split(".");
  const group = parts[0] ?? "";
  const subcommand = parts.slice(1).join(".") || "";

  const params: Record<string, string> = {};
  if (paramStr) {
    for (const pair of paramStr.split(",")) {
      const [key, ...valueParts] = pair.split("=");
      if (key) {
        params[key.trim()] = valueParts.join("=").trim();
      }
    }
  }

  return { group, subcommand, params };
}

function parseI18nReference(
  reference: string
): { parsed: I18nDirective["parsed"]; filePath: string } | null {
  const parts = reference.split(".");
  if (parts.length < 3) {
    return null; // Need at least locale.file.key
  }

  const locale = parts[0]!;
  const file = parts[1]!;
  const key = parts.slice(2).join("."); // Rest is the key path

  return {
    parsed: { locale, file, key },
    filePath: `docs/lang/${locale}/${file}.json`,
  };
}

/**
 * Parse template directives from markdown content
 */
export function parseTemplateDirectives(content: string): TemplateDirective[] {
  const directives: TemplateDirective[] = [];
  const lines = content.split("\n");

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]!;
    const lineNumber = i + 1;

    // Parse fragment directives
    FRAGMENT_PATTERN.lastIndex = 0;
    let match;
    while ((match = FRAGMENT_PATTERN.exec(line)) !== null) {
      const [raw, source] = match;
      if (source) {
        const parsed = parseFragmentSource(source);
        if (parsed) {
          directives.push({
            type: "fragment",
            source,
            parsed,
            line: lineNumber,
            raw: raw!,
          });
        }
      }
    }

    // Parse LLM directives
    LLM_PATTERN.lastIndex = 0;
    while ((match = LLM_PATTERN.exec(line)) !== null) {
      const [raw, prompt, appliedFlag] = match;
      if (prompt) {
        directives.push({
          type: "llm",
          prompt,
          applied: appliedFlag === ";applied",
          line: lineNumber,
          raw: raw!,
        });
      }
    }

    // Parse i18n directives
    I18N_PATTERN.lastIndex = 0;
    while ((match = I18N_PATTERN.exec(line)) !== null) {
      const [raw, reference] = match;
      if (reference) {
        const i18nParsed = parseI18nReference(reference);
        if (i18nParsed) {
          directives.push({
            type: "i18n",
            reference,
            parsed: i18nParsed.parsed,
            filePath: i18nParsed.filePath,
            line: lineNumber,
            raw: raw!,
          });
        }
      }
    }

    // Parse cmr directives
    CMR_PATTERN.lastIndex = 0;
    while ((match = CMR_PATTERN.exec(line)) !== null) {
      const [raw, command, appliedFlag] = match;
      if (command) {
        const parsed = parseCmrCommand(command);
        directives.push({
          type: "cmr",
          command,
          parsed,
          applied: appliedFlag === ";applied",
          line: lineNumber,
          raw: raw!,
        });
      }
    }

    // Parse toc directives
    TOC_PATTERN.lastIndex = 0;
    while ((match = TOC_PATTERN.exec(line)) !== null) {
      const [raw, appliedFlag] = match;
      directives.push({
        type: "toc",
        applied: appliedFlag === ";applied",
        line: lineNumber,
        raw: raw!,
      });
    }
  }

  return directives;
}

/**
 * Find all fragments in content
 */
export function findFragments(content: string): FragmentDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is FragmentDirective => d.type === "fragment"
  );
}

/**
 * Find all LLM directives in content
 */
export function findLLMDirectives(content: string): LLMDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is LLMDirective => d.type === "llm"
  );
}

/**
 * Find only pending (not yet applied) LLM directives
 */
export function findPendingLLMDirectives(content: string): LLMDirective[] {
  return findLLMDirectives(content).filter((d) => !d.applied);
}

/**
 * Build applied directive marker
 */
export function buildAppliedLLMDirective(prompt: string): string {
  return `<!-- llm<${prompt};applied> -->`;
}

/**
 * Check if an LLM directive is a submodule tag-generation directive.
 * Tag directives use the `tags:{submodule-name}` prompt convention.
 */
export function isTagDirective(directive: LLMDirective): boolean {
  return directive.prompt.startsWith("tags:");
}

/**
 * Build a pending tag-generation directive for a submodule.
 * Format: <!-- llm<tags:{submoduleName}> -->
 */
export function buildTagDirective(submoduleName: string): string {
  return `<!-- llm<tags:${submoduleName}> -->`;
}

/**
 * Find all i18n directives in content
 */
export function findI18nDirectives(content: string): I18nDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is I18nDirective => d.type === "i18n"
  );
}

/**
 * Find all CMR directives in content
 */
export function findCmrDirectives(content: string): CmrDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is CmrDirective => d.type === "cmr"
  );
}

/**
 * Find only pending (not yet applied) CMR directives
 */
export function findPendingCmrDirectives(content: string): CmrDirective[] {
  return findCmrDirectives(content).filter((d) => !d.applied);
}

/**
 * Build applied CMR directive marker
 */
export function buildAppliedCmrDirective(command: string): string {
  return `<!-- cmr:<${command};applied> -->`;
}

/**
 * Find all toc directives in content
 */
export function findTocDirectives(content: string): TocDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is TocDirective => d.type === "toc"
  );
}

/**
 * Find only pending (not yet applied) toc directives
 */
export function findPendingTocDirectives(content: string): TocDirective[] {
  return findTocDirectives(content).filter((d) => !d.applied);
}

/**
 * Build applied toc directive marker
 */
export function buildAppliedTocDirective(): string {
  return `<!-- toc;applied -->`;
}

/**
 * Replace an applied toc block (directive + previously generated content) in content.
 * Content block extends from the directive to the next header or directive.
 */
export function replaceAppliedTocBlock(
  content: string,
  directive: TocDirective,
  newContent: string
): string {
  const tagIndex = content.indexOf(directive.raw);
  if (tagIndex < 0) return content;

  const afterTag = tagIndex + directive.raw.length;
  const rest = content.slice(afterTag);

  // Find the end of the generated content block:
  // next header line (# ), next directive (<!-- ), or end of content
  const lines = rest.split("\n");
  let blockEndOffset = 0;
  let foundContent = false;

  for (const line of lines) {
    const trimmed = line.trim();

    // Skip blank lines at the start
    if (!foundContent && trimmed === "") {
      blockEndOffset += line.length + 1;
      continue;
    }

    // If we hit a header or directive, stop
    if (trimmed.startsWith("#") || /^<!--\s*(toc|cmr:|llm|fragment|i18n)</.test(trimmed) || /^<!--\s*toc(;applied)?\s*-->/.test(trimmed)) {
      break;
    }

    foundContent = true;
    blockEndOffset += line.length + 1;
  }

  const before = content.slice(0, tagIndex);
  const after = content.slice(afterTag + blockEndOffset);

  return `${before}${newContent}${after}`;
}

/**
 * Build GitHub raw content URL from parsed fragment
 */
export function buildGitHubRawUrl(parsed: FragmentDirective["parsed"]): string | null {
  if (parsed.provider !== "github" || !parsed.owner || !parsed.repo) {
    return null;
  }
  const ref = parsed.ref ?? "main";
  return `https://raw.githubusercontent.com/${parsed.owner}/${parsed.repo}/${ref}/${parsed.path}`;
}
