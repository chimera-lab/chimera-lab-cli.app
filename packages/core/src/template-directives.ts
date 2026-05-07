/**
 * Template Directives Parser
 *
 * Parse and render paired HTML-like directives embedded in markdown comments.
 *
 * Syntax (all directives are paired):
 *   Pending:  <!-- <type attr="value"> --><!-- </type> -->
 *   Applied:  <!-- <type attr="value" applied> -->body<!-- </type> -->
 *
 * Directive types:
 *   var      – inline value substitution:  <!-- <var key="org.name"> --><!-- </var> -->
 *   llm      – AI-generated content:       <!-- <llm prompt="Overview"> --><!-- </llm> -->
 *   fragment – include external content:   <!-- <fragment src="submodule@x/y" mode="content"> --><!-- </fragment> -->
 *   i18n     – localised string:           <!-- <i18n ref="pt.global.intro"> --><!-- </i18n> -->
 *   cmr      – embedded CLI output:        <!-- <cmr cmd="org.stats"> --><!-- </cmr> -->
 *   toc      – auto-generated TOC:         <!-- <toc> --><!-- </toc> -->
 */

export type FragmentSelectionMode = "section" | "content" | "header";

/** All recognized directive type names */
export type DirectiveTypeName = "var" | "llm" | "fragment" | "i18n" | "cmr" | "toc" | "badges";

const BLOCK_TYPES: ReadonlySet<DirectiveTypeName> = new Set(["llm", "fragment", "cmr", "toc", "badges"]);

/** Returns true for block-level directives whose body is wrapped with surrounding newlines */
export function isBlockDirective(type: DirectiveTypeName): boolean {
  return BLOCK_TYPES.has(type);
}

// ─── Directive interfaces ─────────────────────────────────────────────────────

/**
 * Fragment directive for including external content.
 * Format: <!-- <fragment src="url" mode="section"> --><!-- </fragment> -->
 */
export interface FragmentDirective {
  type: "fragment";
  /** Source URL or path */
  source: string;
  /** Parsed URL components */
  parsed: {
    provider: "github" | "gitlab" | "bitbucket" | "local" | "submodule" | "invalid";
    owner?: string;
    repo?: string;
    submodule?: string;
    ref?: string;
    path: string;
    fragment?: string;
    mode?: FragmentSelectionMode;
    parseError?: string;
  };
  /** Whether this directive has been applied */
  applied: boolean;
  /** Line number of the opening tag */
  line: number;
  /** Full opening tag text */
  rawOpen: string;
  /** Full closing tag text */
  rawClose: string;
  /** Resolved content (empty when pending) */
  innerContent: string;
}

/**
 * AI/LLM directive for generated content.
 * Format: <!-- <llm prompt="Overview"> --><!-- </llm> -->
 */
export interface LLMDirective {
  type: "llm";
  /** Prompt text */
  prompt: string;
  /** Whether this directive has been applied */
  applied: boolean;
  /** Line number of the opening tag */
  line: number;
  /** Full opening tag text */
  rawOpen: string;
  /** Full closing tag text */
  rawClose: string;
  /** Generated content (empty when pending) */
  innerContent: string;
}

/**
 * Internationalization directive for localized content.
 * Format: <!-- <i18n ref="pt.global.introduction"> --><!-- </i18n> -->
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
  /** Whether this directive has been applied */
  applied: boolean;
  /** Line number of the opening tag */
  line: number;
  /** Full opening tag text */
  rawOpen: string;
  /** Full closing tag text */
  rawClose: string;
  /** Resolved string value (empty when pending) */
  innerContent: string;
}

/**
 * CMR CLI directive for embedding CLI command output.
 * Format: <!-- <cmr cmd="org.stats"> --><!-- </cmr> -->
 * With params: <!-- <cmr cmd="org.list[suffix=app]"> --><!-- </cmr> -->
 */
export interface CmrDirective {
  type: "cmr";
  /** Full command string (e.g., "org.stats", "org.list[suffix=app]") */
  command: string;
  /** Parsed command parts */
  parsed: {
    /** Command group (e.g., "org", "project") */
    group: string;
    /** Subcommand (e.g., "list", "stats") */
    subcommand: string;
    /** Optional parameters */
    params: Record<string, string>;
  };
  /** Whether content has already been generated */
  applied: boolean;
  /** Line number of the opening tag */
  line: number;
  /** Full opening tag text */
  rawOpen: string;
  /** Full closing tag text */
  rawClose: string;
  /** Generated content (empty when pending) */
  innerContent: string;
}

/**
 * TOC directive for auto-generated table of contents.
 * Format: <!-- <toc> --><!-- </toc> -->
 */
export interface TocDirective {
  type: "toc";
  /** Whether content has already been generated */
  applied: boolean;
  /** Line number of the opening tag */
  line: number;
  /** Full opening tag text */
  rawOpen: string;
  /** Full closing tag text */
  rawClose: string;
  /** Generated TOC content (empty when pending) */
  innerContent: string;
}

/**
 * Badges directive for rendering shields.io badge markdown.
 * Format: <!-- <badges provider="shields.io" name="my-badge"> --><!-- </badges> -->
 * Applied: <!-- <badges provider="shields.io" name="my-badge" applied> -->[![...](...)](#)<!-- </badges> -->
 *
 * The `name` attribute references a badge defined in .chimera-lab/config.json badges[].
 * Multiple badges can be referenced using a comma-separated list in `name`.
 *
 * Any extra attributes beyond `provider`, `name`, and `applied` are collected as `overrides`
 * and applied on top of the per-badge config values. Supported override keys:
 *   style — shields.io style (flat, flat-square, plastic, for-the-badge, social)
 *   color — badge color (hex without # or named color)
 *   label — left-side label text
 * Example: <!-- <badges name="license,stars" style="for-the-badge"> --><!-- </badges> -->
 */
export interface BadgesDirective {
  type: "badges";
  /** Badge provider (e.g. "shields.io") */
  provider: string;
  /**
   * Comma-separated badge name(s) referencing config.badges[].name.
   * E.g. name="version" or name="version,license,build"
   */
  name: string;
  /**
   * Directive-level overrides applied on top of per-badge config values.
   * Keys map directly to BadgeDefinition fields (e.g. style, color, label).
   */
  overrides: Record<string, string>;
  /**
   * Rendering layout for the badge group.
   * - "block": one badge per line (default)
   * - "inline": all badges on a single line separated by spaces
   */
  layout: "block" | "inline";
  /** Whether this directive has been applied */
  applied: boolean;
  /** Line number of the opening tag */
  line: number;
  /** Full opening tag text */
  rawOpen: string;
  /** Full closing tag text */
  rawClose: string;
  /** Rendered badge markdown (empty when pending) */
  innerContent: string;
}

/**
 * Template variable directive for inline value substitution.
 * Format: <!-- <var key="org.name"> --><!-- </var> -->
 * Applied: <!-- <var key="org.name" applied> -->chimera-lab<!-- </var> -->
 *
 * Recognised keys (resolved by the CLI render pipeline):
 *   "org.name"          – organisation name (from settings/meta or path).
 *   "repo.name"         – repository name (from metadata.repo.name or path).
 *   "repo.type"         – repository type (from metadata.repo.type).
 *   "repo.remote"       – git origin URL.
 *   "repo.owner"        – GitHub owner parsed from repo.remote.
 *   "repo.url"          – canonical https://github.com/OWNER/REPO URL.
 *   "repo.description"  – repository description (from metadata.description).
 *   "repo.tagline"      – first 3 metadata.tags joined with " · ".
 *   "var.<key>"         – passthrough from settings.vars.
 */
export interface VarDirective {
  type: "var";
  /** Variable key (e.g., "repo.name", "org.name") */
  key: string;
  /** Whether this directive has been applied */
  applied: boolean;
  /** Line number of the opening tag */
  line: number;
  /** Full opening tag text */
  rawOpen: string;
  /** Full closing tag text */
  rawClose: string;
  /** Substituted value (empty when pending) */
  innerContent: string;
}

/** Union of all template directives */
export type TemplateDirective =
  | FragmentDirective
  | LLMDirective
  | I18nDirective
  | CmrDirective
  | TocDirective
  | BadgesDirective
  | VarDirective;

// ─── Patterns ─────────────────────────────────────────────────────────────────

// Opening tag: <!-- <type attr="value" ...> -->
const OPEN_TAG_PATTERN =
  /<!--\s*<(var|llm|fragment|i18n|cmr|toc|badges)\b([^>]*?)>\s*-->/g;

// Closing tag: <!-- </type> -->
const CLOSE_TAG_PATTERN =
  /<!--\s*<\/(var|llm|fragment|i18n|cmr|toc|badges)>\s*-->/g;

// ─── Attribute parser ─────────────────────────────────────────────────────────

/**
 * Parse an HTML-style attribute string.
 * Supports: key="value"  key='value'  barekey
 */
function parseAttrs(attrStr: string): Record<string, string | true> {
  const attrs: Record<string, string | true> = {};
  const RE = /([\w][\w.-]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|(\S+)))?/g;
  let m: RegExpExecArray | null;
  while ((m = RE.exec(attrStr)) !== null) {
    const [, key, dq, sq, bare] = m;
    if (key) {
      const val = dq ?? sq ?? bare;
      attrs[key] = val !== undefined ? val : true;
    }
  }
  return attrs;
}

/** Escape a string for use in a double-quoted HTML-like attribute value */
function escapeAttrValue(value: string): string {
  return value.replace(/"/g, "&quot;");
}

// ─── Internal helpers ─────────────────────────────────────────────────────────

/** Build a fast line-number mapper for a given content string */
function buildLineMapper(content: string): (idx: number) => number {
  const offsets: number[] = [0];
  for (let i = 0; i < content.length; i++) {
    if (content[i] === "\n") offsets.push(i + 1);
  }
  return (idx: number): number => {
    let lo = 0;
    let hi = offsets.length - 1;
    while (lo < hi) {
      const mid = Math.floor((lo + hi + 1) / 2);
      if ((offsets[mid] ?? Infinity) <= idx) lo = mid;
      else hi = mid - 1;
    }
    return lo + 1;
  };
}

// ─── URL / reference parsers ──────────────────────────────────────────────────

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
 * Parse a submodule reference.
 * Format: submodule@name/path/to/file#fragment
 */
function parseSubmodulePath(url: string): FragmentDirective["parsed"] | null {
  const match = url.match(/^submodule@(.+?)(?:#(.+))?$/);
  if (!match) return null;
  const [, path, fragment] = match;
  return {
    provider: "submodule",
    path: path!,
    fragment,
    mode: "section",
  };
}

/**
 * Parse a local file path.
 * Legacy: file.content@./path or local.header@./path (mode embedded in source)
 * New: ./path with mode as a separate attribute
 */
function parseLocalPath(url: string): FragmentDirective["parsed"] | null {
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
  const match = url.match(/^(\.?\/[^#]+)(?:#(.+))?$/);
  if (match) {
    const [, path, fragment] = match;
    return { provider: "local", path: path!, fragment, mode: "section" };
  }
  return null;
}

/**
 * Parse a fragment source URL (handles all providers and legacy mode-embedded formats)
 */
function parseFragmentSource(source: string): FragmentDirective["parsed"] | null {
  const submoduleParsed = parseSubmodulePath(source);
  if (submoduleParsed) return submoduleParsed;

  const ghParsed = parseGitHubUrl(source);
  if (ghParsed) return ghParsed;

  if (
    source.startsWith("github@") ||
    source.startsWith("https://github.com/") ||
    source.startsWith("http://github.com/")
  ) {
    return {
      provider: "invalid",
      path: source,
      parseError:
        "Invalid GitHub fragment format. Use github@owner/repo/blob/branch/path#anchor or https://github.com/owner/repo/blob/branch/path#anchor",
    };
  }

  const localParsed = parseLocalPath(source);
  if (localParsed) return localParsed;

  return { provider: "local", path: source };
}

/**
 * Parse a CMR command string.
 * Format: group.subcommand  or  group.subcommand[key=value,key2=value2]
 * Validates that group and subcommand are non-empty.
 * Throws if cmd is malformed.
 */
function parseCmrCommand(command: string): CmrDirective["parsed"] {
  if (!command || typeof command !== "string" || command.trim().length === 0) {
    throw new Error(`Invalid CMR command: empty or malformed cmd attribute`);
  }

  const bracketMatch = command.match(/^([^[]+)(?:\[([^\]]*)\])?$/);
  const dotCommand = bracketMatch?.[1] ?? command;
  const paramStr = bracketMatch?.[2];

  const parts = dotCommand.split(".");
  const group = parts[0]?.trim() ?? "";
  const subcommand = parts.slice(1).join(".").trim() || "";

  // Validate that both group and subcommand are present and non-empty
  if (!group || !subcommand) {
    throw new Error(
      `Invalid CMR command "${command}": expected format "group.subcommand[params]", ` +
      `got group="${group}", subcommand="${subcommand}"`
    );
  }

  const params: Record<string, string> = {};
  if (paramStr) {
    for (const pair of paramStr.split(",")) {
      const [key, ...valueParts] = pair.split("=");
      if (!key) continue;

      const normalizedKey = key.trim();
      const normalizedValue = valueParts.join("=").trim();
      if (valueParts.length === 0) {
        // Support flag-style params such as [json] as shorthand for output=json.
        if (normalizedKey === "json") {
          params.output = "json";
        } else {
          params[normalizedKey] = "true";
        }
      } else {
        params[normalizedKey] = normalizedValue;
      }
    }
  }

  return { group, subcommand, params };
}

/**
 * Parse an i18n reference string.
 * Format: locale.file.key or locale.file.key.subkey.etc
 */
function parseI18nReference(
  reference: string
): { parsed: I18nDirective["parsed"]; filePath: string } | null {
  const parts = reference.split(".");
  if (parts.length < 3) return null;

  const locale = parts[0]!;
  const file = parts[1]!;
  const key = parts.slice(2).join(".");

  return {
    parsed: { locale, file, key },
    filePath: `docs/lang/${locale}/${file}.json`,
  };
}

/** Build a TemplateDirective node from parsed tag components */
function buildDirective(
  type: DirectiveTypeName,
  attrs: Record<string, string | true>,
  applied: boolean,
  line: number,
  rawOpen: string,
  rawClose: string,
  innerContent: string
): TemplateDirective | null {
  switch (type) {
    case "llm": {
      const prompt = typeof attrs["prompt"] === "string" ? attrs["prompt"] : "";
      return { type, prompt, applied, line, rawOpen, rawClose, innerContent };
    }
    case "var": {
      const key = typeof attrs["key"] === "string" ? attrs["key"] : "";
      if (!key) return null;
      return { type, key, applied, line, rawOpen, rawClose, innerContent };
    }
    case "cmr": {
      const cmd = typeof attrs["cmd"] === "string" ? attrs["cmd"] : "";
      if (!cmd) return null;
      let parsed: CmrDirective["parsed"];
      try {
        parsed = parseCmrCommand(cmd);
      } catch (error) {
        // Invalid cmd format: skip this directive
        return null;
      }
      return { type, command: cmd, parsed, applied, line, rawOpen, rawClose, innerContent };
    }
    case "toc": {
      return { type, applied, line, rawOpen, rawClose, innerContent };
    }
    case "i18n": {
      const ref = typeof attrs["ref"] === "string" ? attrs["ref"] : "";
      if (!ref) return null;
      const i18nParsed = parseI18nReference(ref);
      if (!i18nParsed) return null;
      return {
        type,
        reference: ref,
        parsed: i18nParsed.parsed,
        filePath: i18nParsed.filePath,
        applied,
        line,
        rawOpen,
        rawClose,
        innerContent,
      };
    }
    case "fragment": {
      const src = typeof attrs["src"] === "string" ? attrs["src"] : "";
      if (!src) return null;
      const parsed = parseFragmentSource(src) ?? { provider: "invalid" as const, path: src };
      // Mode attribute overrides any mode embedded in the source string
      const modeAttr =
        typeof attrs["mode"] === "string" ? (attrs["mode"] as FragmentSelectionMode) : undefined;
      if (modeAttr) parsed.mode = modeAttr;
      return { type, source: src, parsed, applied, line, rawOpen, rawClose, innerContent };
    }
    case "badges": {
      const provider = typeof attrs["provider"] === "string" ? attrs["provider"] : "shields.io";
      const name = typeof attrs["name"] === "string" ? attrs["name"] : "";
      if (!name) return null;
      const layoutAttr = attrs["layout"];
      const layout: "block" | "inline" =
        layoutAttr === "inline" ? "inline" : "block";
      const RESERVED_ATTRS = new Set(["provider", "name", "applied", "layout"]);
      const overrides: Record<string, string> = {};
      for (const [k, v] of Object.entries(attrs)) {
        if (!RESERVED_ATTRS.has(k) && typeof v === "string") {
          overrides[k] = v;
        }
      }
      return { type, provider, name, overrides, layout, applied, line, rawOpen, rawClose, innerContent };
    }
  }
}

// ─── Public parser ────────────────────────────────────────────────────────────

/**
 * Parse all template directives from markdown content.
 * Returns directives in document order.
 */
export function parseTemplateDirectives(content: string): TemplateDirective[] {
  const getLine = buildLineMapper(content);

  interface OpenTag {
    type: DirectiveTypeName;
    attrsStr: string;
    raw: string;
    index: number;
    line: number;
  }
  interface CloseTag {
    type: DirectiveTypeName;
    raw: string;
    index: number;
  }

  const opens: OpenTag[] = [];
  const closes: CloseTag[] = [];

  OPEN_TAG_PATTERN.lastIndex = 0;
  let m: RegExpExecArray | null;
  while ((m = OPEN_TAG_PATTERN.exec(content)) !== null) {
    opens.push({
      type: m[1]! as DirectiveTypeName,
      attrsStr: (m[2] ?? "").trim(),
      raw: m[0],
      index: m.index,
      line: getLine(m.index),
    });
  }

  CLOSE_TAG_PATTERN.lastIndex = 0;
  while ((m = CLOSE_TAG_PATTERN.exec(content)) !== null) {
    closes.push({
      type: m[1]! as DirectiveTypeName,
      raw: m[0],
      index: m.index,
    });
  }

  const directives: TemplateDirective[] = [];
  const usedCloseIndices = new Set<number>();

  for (const open of opens) {
    // Find the nearest unused close tag of the same type after this open tag
    const close = closes.find(
      (c) =>
        c.type === open.type &&
        c.index > open.index &&
        !usedCloseIndices.has(c.index)
    );
    if (!close) continue; // malformed — no matching close tag

    usedCloseIndices.add(close.index);

    const innerContent = content.slice(open.index + open.raw.length, close.index);
    const attrs = parseAttrs(open.attrsStr);
    const applied = "applied" in attrs;

    const directive = buildDirective(
      open.type,
      attrs,
      applied,
      open.line,
      open.raw,
      close.raw,
      innerContent
    );
    if (directive) directives.push(directive);
  }

  return directives;
}

// ─── Find helpers ─────────────────────────────────────────────────────────────

/** Find all fragment directives in content */
export function findFragments(content: string): FragmentDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is FragmentDirective => d.type === "fragment"
  );
}

/** Find all LLM directives in content */
export function findLLMDirectives(content: string): LLMDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is LLMDirective => d.type === "llm"
  );
}

/** Find only pending (not yet applied) LLM directives */
export function findPendingLLMDirectives(content: string): LLMDirective[] {
  return findLLMDirectives(content).filter((d) => !d.applied);
}

/** Find all i18n directives in content */
export function findI18nDirectives(content: string): I18nDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is I18nDirective => d.type === "i18n"
  );
}

/** Find all CMR directives in content */
export function findCmrDirectives(content: string): CmrDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is CmrDirective => d.type === "cmr"
  );
}

/** Find only pending (not yet applied) CMR directives */
export function findPendingCmrDirectives(content: string): CmrDirective[] {
  return findCmrDirectives(content).filter((d) => !d.applied);
}

/** Find all TOC directives in content */
export function findTocDirectives(content: string): TocDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is TocDirective => d.type === "toc"
  );
}

/** Find only pending (not yet applied) TOC directives */
export function findPendingTocDirectives(content: string): TocDirective[] {
  return findTocDirectives(content).filter((d) => !d.applied);
}

/** Find all badges directives in content */
export function findBadgesDirectives(content: string): BadgesDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is BadgesDirective => d.type === "badges"
  );
}

/** Find all pending (unapplied) badges directives in content */
export function findPendingBadgesDirectives(content: string): BadgesDirective[] {
  return findBadgesDirectives(content).filter((d) => !d.applied);
}

/** Find all var directives in content */
export function findVarDirectives(content: string): VarDirective[] {
  return parseTemplateDirectives(content).filter(
    (d): d is VarDirective => d.type === "var"
  );
}

/** Find only pending (not yet applied) var directives */
export function findPendingVarDirectives(content: string): VarDirective[] {
  return findVarDirectives(content).filter((d) => !d.applied);
}

/**
 * Returns true when a var directive's open tag sits inside a Markdown URL.
 *
 * A Markdown URL is the content between `(` and `)` in `[text](url)` or
 * `[![alt](img-url)](link-url)`.  HTML comment tags inside a URL break
 * most Markdown renderers, so var directives in that position should have
 * their wrapper stripped (see `replaceDirectiveContent` with `stripWrapper`).
 */
export function isVarDirectiveInUrl(content: string, directive: VarDirective): boolean {
  const openIdx = content.indexOf(directive.rawOpen);
  if (openIdx < 0) return false;
  // Find the start of the line containing openIdx
  const lineStart = content.lastIndexOf("\n", openIdx - 1) + 1;
  const lineEnd = content.indexOf("\n", openIdx);
  const line = content.slice(lineStart, lineEnd < 0 ? content.length : lineEnd);
  const posInLine = openIdx - lineStart;
  // Look backwards from the directive position on this line for an open paren
  // that is not yet closed — that means we are inside a URL argument.
  const before = line.slice(0, posInLine);
  const lastOpen = before.lastIndexOf("(");
  return lastOpen >= 0 && !before.slice(lastOpen + 1).includes(")");
}

// ─── Replacement helper ───────────────────────────────────────────────────────

/**
 * Replace the inner content of a paired directive in the document.
 *
 * Locates rawOpen and rawClose in content and replaces everything between
 * them with newBody. When markApplied is true, adds the `applied` attribute
 * to the open tag if not already present.
 */
export function replaceDirectiveContent(
  content: string,
  directive: { rawOpen: string; rawClose: string },
  newBody: string,
  opts?: { markApplied?: boolean; stripWrapper?: boolean }
): string {
  const { rawOpen, rawClose } = directive;
  const openIdx = content.indexOf(rawOpen);
  if (openIdx < 0) return content;
  const closeIdx = content.indexOf(rawClose, openIdx + rawOpen.length);
  if (closeIdx < 0) return content;

  if (opts?.stripWrapper) {
    // Remove the HTML comment wrapper entirely — only the value remains.
    // Used when the directive is inside a Markdown URL where comment tags
    // break the URL parser.
    return (
      content.slice(0, openIdx) +
      newBody +
      content.slice(closeIdx + rawClose.length)
    );
  }

  let open = rawOpen;
  if (opts?.markApplied && !/\bapplied\b/.test(rawOpen)) {
    // Insert `applied` before the closing `> -->` of the open tag
    open = rawOpen.replace(/\s*>\s*-->\s*$/, " applied> -->");
  }

  return (
    content.slice(0, openIdx) +
    open +
    newBody +
    rawClose +
    content.slice(closeIdx + rawClose.length)
  );
}

// ─── Directive builders ───────────────────────────────────────────────────────

/** Build an opening tag string */
function buildOpenTag(type: string, attrs: Record<string, string>): string {
  const parts = Object.entries(attrs).map(([k, v]) => `${k}="${escapeAttrValue(v)}"`);
  return parts.length > 0
    ? `<!-- <${type} ${parts.join(" ")}> -->`
    : `<!-- <${type}> -->`;
}

/** Build a closing tag string */
function buildCloseTag(type: string): string {
  return `<!-- </${type}> -->`;
}

/** Build a pending (unapplied) directive block: open immediately followed by close */
function buildPendingBlock(type: string, attrs: Record<string, string>): string {
  return `${buildOpenTag(type, attrs)}${buildCloseTag(type)}`;
}

/** Build a pending var directive */
export function buildPendingVarDirective(key: string): string {
  return buildPendingBlock("var", { key });
}

/** Build a pending LLM directive */
export function buildPendingLLMDirective(prompt: string): string {
  return buildPendingBlock("llm", { prompt });
}

/** Build a pending fragment directive */
export function buildPendingFragmentDirective(
  src: string,
  mode?: FragmentSelectionMode
): string {
  const attrs: Record<string, string> = { src };
  if (mode && mode !== "section") attrs["mode"] = mode;
  return buildPendingBlock("fragment", attrs);
}

/** Build a pending i18n directive */
export function buildPendingI18nDirective(ref: string): string {
  return buildPendingBlock("i18n", { ref });
}

/** Build a pending CMR directive */
export function buildPendingCmrDirective(cmd: string): string {
  return buildPendingBlock("cmr", { cmd });
}

/** Build a pending TOC directive */
export function buildPendingTocDirective(): string {
  return buildPendingBlock("toc", {});
}

/**
 * Build a complete applied LLM directive block (for tag generation / direct insertion).
 * Wraps body with the applied open tag and close tag.
 */
export function buildAppliedLLMBlock(prompt: string, body: string): string {
  const open = `<!-- <llm prompt="${escapeAttrValue(prompt)}" applied> -->`;
  const close = `<!-- </llm> -->`;
  return `${open}\n\n${body}\n\n${close}`;
}

/**
 * Build a complete applied CMR directive block.
 * Wraps body with the applied open tag and close tag.
 */
export function buildAppliedCmrBlock(cmd: string, body: string): string {
  const open = `<!-- <cmr cmd="${escapeAttrValue(cmd)}" applied> -->`;
  const close = `<!-- </cmr> -->`;
  return `${open}\n\n${body}\n\n${close}`;
}

// ─── GitHub raw URL builder ───────────────────────────────────────────────────

/**
 * Build a GitHub raw content URL from a parsed fragment directive.
 */
export function buildGitHubRawUrl(parsed: FragmentDirective["parsed"]): string | null {
  if (parsed.provider !== "github" || !parsed.owner || !parsed.repo) {
    return null;
  }
  const ref = parsed.ref ?? "main";
  return `https://raw.githubusercontent.com/${parsed.owner}/${parsed.repo}/${ref}/${parsed.path}`;
}
