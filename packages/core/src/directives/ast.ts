/**
 * Layout Directive AST
 *
 * Discriminated-union node types for the recursive-descent directive parser.
 * Only layout directives (`<list>`, `<table>`) and their children (`<data>`,
 * nested `<cmr>`) are modelled here.  Legacy flat directives keep their
 * existing representation in `template-directives.ts`.
 *
 * Naming convention mirrors the HTML-comment syntax used in markdown files:
 *   <!-- <list order="unordered" text="topics.*.name"> -->
 *     <!-- <data name="topics"> -->
 *       <!-- <cmr cmd="org.topic[output=json]"> -->
 *       <!-- </cmr> -->
 *     <!-- </data> -->
 *   <!-- </list> -->
 */

// ─── Shared base ──────────────────────────────────────────────────────────────

import type { FragmentSelectionMode } from "../template-directives.js";

/** Byte offsets within the source string (exclusive end) */
export interface SourceRange {
  /** Offset of the first character of the opening comment tag */
  start: number;
  /** Offset just past the last character of the closing comment tag */
  end: number;
}

export interface BaseLayoutNode {
  /** Parsed raw attribute string as key→value map */
  attrs: Record<string, string>;
  /** Verbatim opening comment tag, e.g. `<!-- <list order="unordered"> -->` */
  rawOpen: string;
  /** Verbatim closing comment tag, e.g. `<!-- </list> -->` */
  rawClose: string;
  /** Source range covering the entire directive (open through close) */
  range: SourceRange;
  /** True when the directive body has already been rendered (contains `applied` attr) */
  applied: boolean;
}

// ─── Nested <cmr> node ────────────────────────────────────────────────────────

/** Parsed CMR command descriptor — mirrors `CmrDirective["parsed"]` */
export interface CmrParsed {
  group: string;
  subcommand: string;
  params: Record<string, string>;
}

/**
 * A `<cmr>` node nested inside a `<data>` block.
 * When used this way it always runs in `output=json` mode.
 */
export interface LayoutCmrNode extends BaseLayoutNode {
  type: "cmr";
  /** Original command string, e.g. `org.topic[depth=0,path=knowledge.topic]` */
  command: string;
  parsed: CmrParsed;
  /** Rendered content stored here after resolution (empty while pending) */
  innerContent: string;
}

// ─── <data> node ─────────────────────────────────────────────────────────────

/**
 * A `<data name="X">` node that declares a named variable in the parent scope.
 * Its single child is the directive that produces JSON data.
 */
export interface DataNode extends BaseLayoutNode {
  type: "data";
  /** Name under which the resolved value will be available in bindings */
  name: string;
  /** The single data-producing child directive */
  child: LayoutCmrNode;
}

// ─── <list> node ─────────────────────────────────────────────────────────────

/**
 * A `<list>` layout directive.
 *
 * Attributes:
 *   order  – `"ordered"` | `"unordered"` (default: `"unordered"`)
 *   text   – binding expression for item label (required)
 *   link   – binding expression for item URL (optional)
 */
export interface ListNode extends BaseLayoutNode {
  type: "list";
  /** Data children (one `<data>` per named variable in scope) */
  dataChildren: DataNode[];
  /** Rendered body stored here after resolution (empty while pending) */
  innerContent: string;
}

// ─── <table> node ─────────────────────────────────────────────────────────────

/**
 * A `<table>` layout directive.
 *
 * Each attribute (other than `applied`) defines a column:
 *   column-name="binding.expression"
 *
 * Example: `<table name="topics.*.name" link="topics.*.link">`
 *   → two columns: "name" and "link".
 */
export interface TableNode extends BaseLayoutNode {
  type: "table";
  /** Data children */
  dataChildren: DataNode[];
  /** Rendered body stored here after resolution (empty while pending) */
  innerContent: string;
}

// ─── <card> node ─────────────────────────────────────────────────────────────

/**
 * A `<card>` layout directive.
 *
 * Renders items from JSON data as structured Markdown blocks with
 * Header, Link and Context sections. The `layout` attribute controls
 * which fields appear on each line using a grid-template-area-like syntax:
 *   - `,` separates rows (new line)
 *   - `|` separates fields within the same row
 *
 * Example: `<card header="repos.*.name" link="repos.*.url" context="repos.*.desc"
 *                 layout="header|link,context">`
 *   Row 1: heading (linked)
 *   Row 2: context paragraph
 *
 * Attributes:
 *   header  – binding expression for the heading text (required)
 *   link    – binding expression for the URL (optional)
 *   context – binding expression for the body text (optional)
 *   layout  – row/field layout string (default: `"header,context,link"`)
 *   level   – heading level number string, e.g. `"3"` for `###` (inferred if absent)
 */
export interface CardNode extends BaseLayoutNode {
  type: "card";
  /** Data children (one `<data>` per named variable in scope) */
  dataChildren: DataNode[];
  /** Rendered body stored here after resolution (empty while pending) */
  innerContent: string;
}

// ─── Union ────────────────────────────────────────────────────────────────────

/** All layout directive node types */
export type LayoutDirectiveNode = ListNode | TableNode | CardNode;

/** All node types produced by the layout parser */
export type AnyLayoutNode = LayoutDirectiveNode | DataNode | LayoutCmrNode;

/** All node types produced by the code-directive parser */
export type AnyCodeNode = CodeNode | CodeDataNode;

// ─── Flat (non-nesting) directive node types ──────────────────────────────────

// ─── Fragment source (mirrors template-directives.ts) ────────────────────────

/**
 * Fragment source descriptor — mirrors `FragmentDirective["parsed"]` in
 * `template-directives.ts` but defined here as the canonical type.
 */
export type FragmentProvider =
  | "github"
  | "gitlab"
  | "bitbucket"
  | "local"
  | "submodule"
  | "invalid";

export interface FragmentSource {
  provider: FragmentProvider;
  owner?: string;
  repo?: string;
  submodule?: string;
  ref?: string;
  path: string;
  fragment?: string;
  mode?: FragmentSelectionMode;
  parseError?: string;
}

/** `<!-- <var key="org.name"> -->` */
export interface VarNode extends BaseLayoutNode {
  type: "var";
  key: string;
  innerContent: string;
}

// ─── <code> directive nodes ───────────────────────────────────────────────────

/**
 * A `<data name="VAR">` node nested inside a `<code>` block.
 * Unlike the layout `DataNode`, the child here is always a `<var>` (scalar value lookup),
 * not a `<cmr>` (JSON data source).
 */
export interface CodeDataNode extends BaseLayoutNode {
  type: "code-data";
  /** Variable name — must match the identifier used in the fenced code block */
  name: string;
  /** The <var key="..."> child that resolves the scalar value */
  child: VarNode;
}

/**
 * A `<code lang="...">` directive wrapping a fenced code block.
 * After resolution, variable declarations are prepended to the code block body.
 *
 * Attributes:
 *   lang – fenced code block language identifier (required)
 *
 * Example:
 *   <!-- <code lang="bash"> -->
 *   <!-- <data name="REPO_SRC"> -->
 *   <!-- <var key="repo.remote"> --><!-- </var> -->
 *   <!-- </data name="REPO_SRC"> -->
 *   ```bash
 *   git clone $REPO_SRC
 *   ```
 *   <!-- </code> -->
 */
export interface CodeNode extends BaseLayoutNode {
  type: "code";
  /** Fenced code block language — e.g. "bash", "js", "python" */
  lang: string;
  /** Resolved data children providing variable bindings */
  dataChildren: CodeDataNode[];
  /** Raw fenced code block body (lines between the opening and closing fences, exclusive) */
  codeBody: string;
  /** Full rendered output after variable injection (empty while pending) */
  innerContent: string;
}

/** `<!-- <i18n ref="pt.global.intro"> -->` */
export interface I18nNode extends BaseLayoutNode {
  type: "i18n";
  reference: string;
  parsed: { locale: string; file: string; key: string };
  filePath: string;
  innerContent: string;
}

/** `<!-- <fragment src="submodule@name/path" mode="content"> -->` */
export interface FragmentNode extends BaseLayoutNode {
  type: "fragment";
  source: string;
  parsed: FragmentSource;
  innerContent: string;
}

/** `<!-- <llm prompt="Overview"> -->` */
export interface LlmNode extends BaseLayoutNode {
  type: "llm";
  prompt: string;
  innerContent: string;
}

/** `<!-- <toc> -->` */
export interface TocNode extends BaseLayoutNode {
  type: "toc";
  innerContent: string;
}

/** `<!-- <badges provider="shields.io" name="my-badge"> -->` */
export interface BadgesNode extends BaseLayoutNode {
  type: "badges";
  provider: string;
  name: string;
  /** Rendering layout: "block" (one per line) | "inline" (space-separated). Default: "block" */
  layout: "block" | "inline";
  /** Directive-level overrides applied on top of per-badge config values */
  overrides: Record<string, string>;
  innerContent: string;
}

/**
 * Top-level (flat) `<!-- <cmr cmd="org.stats"> -->` directive.
 * Named `FlatCmrNode` to distinguish from the nested `LayoutCmrNode` inside
 * `<data>` blocks.
 */
export interface FlatCmrNode extends BaseLayoutNode {
  type: "flat-cmr";
  command: string;
  parsed: CmrParsed;
  innerContent: string;
}

/** `<!-- <link link="org.contacts.email.security" type="mailto" text="Contact Us"> -->` */
export interface LinkNode extends BaseLayoutNode {
  type: "link";
  /** Var key whose resolved value becomes the URL target */
  linkKey: string;
  /** URL scheme prefix: "mailto", "https", "http", "tel", or "" (none) */
  linkType: string;
  /** Display text for the link; if it contains a "." it is treated as a var key */
  text: string;
  /** Emoji/icon prefix for the display text, e.g. ":link:" */
  icon: string;
  innerContent: string;
}

/** Union of all flat (non-nesting) directive node types */
export type FlatDirectiveNode =
  | VarNode
  | I18nNode
  | FragmentNode
  | LlmNode
  | TocNode
  | BadgesNode
  | FlatCmrNode
  | LinkNode;

/**
 * All directive node types that can appear in a parsed document.
 * Layout nodes (`list`, `table`) may contain nested children; flat nodes do not.
 * Code nodes (`code`) contain nested `code-data` children and a fenced code block.
 */
export type DocumentNode = LayoutDirectiveNode | FlatDirectiveNode | CodeNode;
