/**
 * Three-way merge used by `repo template upgrade`.
 *
 * base   = template content at the last applied commit
 * ours   = repo file (local edits)
 * theirs = current template file
 *
 * The merge unit depends on the file type:
 * - Markdown: top-level AST blocks (headings, paragraphs, lists, code blocks).
 * - JSON/YAML objects: keys, merged recursively. Arrays and scalars are atomic.
 * - Anything else: lines.
 *
 * Block and line merging delegate to `git merge-file`, so conflict detection matches git.
 */
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { extname, join } from "node:path";
import { isDeepStrictEqual } from "node:util";
import { parse as parseYaml, stringify as stringifyYaml } from "yaml";
import { getASTParser } from "@chimera-lab/core";

export interface TemplateMergeInput {
  /** Path relative to the template root. Selects the merge strategy by extension. */
  file: string;
  /** Template content at the last applied commit (empty when unknown). */
  base: Buffer;
  /** Repo content. */
  ours: Buffer;
  /** Current template content. */
  theirs: Buffer;
}

export interface TemplateMergeResult {
  /** Merged bytes, or null when a binary file conflicts and cannot hold markers. */
  content: Buffer | null;
  /** Number of conflicts. Zero means a clean merge. */
  conflicts: number;
}

const LABEL_OURS = "local";
const LABEL_BASE = "base";
const LABEL_THEIRS = "template";
const MARKDOWN_EXTENSIONS = new Set([".md", ".mdx", ".markdown"]);
const STRUCTURED_EXTENSIONS = new Set([".json", ".yaml", ".yml"]);
const CONFLICT_TOKEN = /__CMR_CONFLICT_(\d+)__/;

type Obj = Record<string, unknown>;
type Entry = { present: true; value: unknown } | { present: false };
const ABSENT: Entry = { present: false };
const CONFLICT = Symbol("conflict");

interface StructuredConflict {
  key: string;
  ours: Entry;
  theirs: Entry;
}

export function mergeTemplateFile(input: TemplateMergeInput): TemplateMergeResult {
  const { base, ours, theirs } = input;

  // Trivial cases, as git does: a side that did not change yields the other side.
  // Compared as bytes so a one-sided change is never re-serialised.
  if (ours.equals(theirs) || base.equals(theirs)) return { content: ours, conflicts: 0 };
  if (base.equals(ours)) return { content: theirs, conflicts: 0 };
  if (!isText(base) || !isText(ours) || !isText(theirs)) return { content: null, conflicts: 1 };

  const ext = extname(input.file).toLowerCase();
  const baseText = base.toString("utf-8");
  const oursText = ours.toString("utf-8");
  const theirsText = theirs.toString("utf-8");

  if (MARKDOWN_EXTENSIONS.has(ext)) {
    return toResult(
      mergeUnits(markdownUnits(baseText), markdownUnits(oursText), markdownUnits(theirsText))
    );
  }
  if (STRUCTURED_EXTENSIONS.has(ext)) {
    const structured = mergeStructured(ext, baseText, oursText, theirsText);
    if (structured) return structured;
  }
  return toResult(mergeUnits(lineUnits(baseText), lineUnits(oursText), lineUnits(theirsText)));
}

function isText(buffer: Buffer): boolean {
  return !buffer.includes(0) && Buffer.from(buffer.toString("utf-8"), "utf-8").equals(buffer);
}

function toResult(merged: { text: string; conflicts: number }): TemplateMergeResult {
  return { content: Buffer.from(merged.text, "utf-8"), conflicts: merged.conflicts };
}

/** Split into lines, each keeping its trailing newline. */
function lineUnits(text: string): string[] {
  if (text === "") return [];
  const normalized = text.endsWith("\n") ? text : `${text}\n`;
  return normalized.split(/(?<=\n)/);
}

/**
 * Top-level markdown blocks. Gaps between blocks (blank lines) are separate units so that
 * conflict markers only wrap block content.
 */
function markdownUnits(text: string): string[] {
  const lines = lineUnits(text);
  const tokens = getASTParser().parse(lines.join(""));
  const units: string[] = [];
  let start = 0;
  const pushRange = (from: number, to: number): void => {
    if (to > from) units.push(lines.slice(from, to).join(""));
  };
  for (const token of tokens) {
    if (token.level !== 0 || token.nesting === -1 || !token.map) continue;
    const [blockStart, blockEnd] = token.map;
    if (blockEnd <= start) continue;
    pushRange(start, blockStart);
    pushRange(blockStart, blockEnd);
    start = blockEnd;
  }
  pushRange(start, lines.length);
  return units;
}

/**
 * Run `git merge-file` over units. Each unit is replaced by a numeric id so that git's
 * line-based diff compares whole units, then ids are mapped back to their text.
 */
function mergeUnits(
  base: string[],
  ours: string[],
  theirs: string[]
): { text: string; conflicts: number } {
  const table: string[] = [];
  const ids = new Map<string, number>();
  const encode = (units: string[]): string =>
    units
      .map((unit) => {
        let id = ids.get(unit);
        if (id === undefined) {
          id = table.length;
          table.push(unit);
          ids.set(unit, id);
        }
        return `${id}\n`;
      })
      .join("");

  const dir = mkdtempSync(join(tmpdir(), "cmr-template-merge-"));
  try {
    const oursPath = join(dir, "ours");
    const basePath = join(dir, "base");
    const theirsPath = join(dir, "theirs");
    writeFileSync(oursPath, encode(ours));
    writeFileSync(basePath, encode(base));
    writeFileSync(theirsPath, encode(theirs));

    const run = spawnSync(
      "git",
      [
        "merge-file",
        "-p",
        "-L",
        LABEL_OURS,
        "-L",
        LABEL_BASE,
        "-L",
        LABEL_THEIRS,
        oursPath,
        basePath,
        theirsPath,
      ],
      { encoding: "utf-8" }
    );
    if (run.error || run.stderr || run.status === null) {
      throw new Error(`git merge-file failed: ${run.stderr || run.error?.message || "no status"}`);
    }

    let text = "";
    for (const line of run.stdout.split(/(?<=\n)/)) {
      const bare = line.endsWith("\n") ? line.slice(0, -1) : line;
      if (bare === "") continue;
      if (bare.startsWith("<<<<<<<") || bare === "=======" || bare.startsWith(">>>>>>>")) {
        text += `${bare}\n`;
        continue;
      }
      const unit = table[Number(bare)];
      if (unit === undefined) {
        throw new Error(`git merge-file returned an unknown unit id: ${bare}`);
      }
      text += unit;
    }
    return { text, conflicts: run.status };
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

/** Returns null when any side is not a JSON/YAML object, so the caller falls back to lines. */
function mergeStructured(
  ext: string,
  base: string,
  ours: string,
  theirs: string
): TemplateMergeResult | null {
  const parsedBase = base.trim() === "" ? {} : parseObject(ext, base);
  const parsedOurs = parseObject(ext, ours);
  const parsedTheirs = parseObject(ext, theirs);
  if (!parsedBase || !parsedOurs || !parsedTheirs) return null;

  const conflicts: StructuredConflict[] = [];
  const merged = mergeObjects(parsedBase, parsedOurs, parsedTheirs, conflicts);
  return toResult({
    text: renderStructured(ext, merged, conflicts),
    conflicts: conflicts.length,
  });
}

function parseObject(ext: string, text: string): Obj | null {
  try {
    const value: unknown = ext === ".json" ? JSON.parse(text) : parseYaml(text);
    return isPlainObject(value) ? value : null;
  } catch {
    return null;
  }
}

function isPlainObject(value: unknown): value is Obj {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function entryOf(obj: Obj, key: string): Entry {
  return Object.prototype.hasOwnProperty.call(obj, key)
    ? { present: true, value: obj[key] }
    : ABSENT;
}

function sameEntry(a: Entry, b: Entry): boolean {
  if (!a.present || !b.present) return a.present === b.present;
  return isDeepStrictEqual(a.value, b.value);
}

function mergeObjects(base: Obj, ours: Obj, theirs: Obj, conflicts: StructuredConflict[]): Obj {
  const merged: Obj = {};
  const keys = new Set([...Object.keys(ours), ...Object.keys(theirs)]);
  for (const key of keys) {
    const oursEntry = entryOf(ours, key);
    const theirsEntry = entryOf(theirs, key);
    const result = mergeEntry(entryOf(base, key), oursEntry, theirsEntry, conflicts);
    if (result === CONFLICT) {
      merged[key] = `__CMR_CONFLICT_${conflicts.length}__`;
      conflicts.push({ key, ours: oursEntry, theirs: theirsEntry });
    } else if (result.present) {
      merged[key] = result.value;
    }
  }
  return merged;
}

function mergeEntry(
  base: Entry,
  ours: Entry,
  theirs: Entry,
  conflicts: StructuredConflict[]
): Entry | typeof CONFLICT {
  if (sameEntry(ours, theirs)) return ours;
  if (sameEntry(base, ours)) return theirs;
  if (sameEntry(base, theirs)) return ours;
  if (ours.present && theirs.present && isPlainObject(ours.value) && isPlainObject(theirs.value)) {
    const baseObj = base.present && isPlainObject(base.value) ? base.value : {};
    return { present: true, value: mergeObjects(baseObj, ours.value, theirs.value, conflicts) };
  }
  return CONFLICT;
}

/**
 * Serialise the merged object and replace each placeholder line with git-style markers.
 * Each side is rendered as a `key: value` entry at the placeholder's indentation.
 */
function renderStructured(ext: string, merged: Obj, conflicts: StructuredConflict[]): string {
  const json = ext === ".json";
  const body = json ? `${JSON.stringify(merged, null, 2)}\n` : stringifyYaml(merged);
  const out: string[] = [];

  for (const line of body.split("\n")) {
    const match = CONFLICT_TOKEN.exec(line);
    const conflict = match ? conflicts[Number(match[1])] : undefined;
    if (!conflict) {
      out.push(line);
      continue;
    }
    const indent = /^\s*/.exec(line)?.[0] ?? "";
    const comma = line.trimEnd().endsWith(",") ? "," : "";
    out.push(`${indent}<<<<<<< ${LABEL_OURS}`);
    out.push(...sideLines(json, indent, conflict.key, conflict.ours, comma));
    out.push(`${indent}=======`);
    out.push(...sideLines(json, indent, conflict.key, conflict.theirs, comma));
    out.push(`${indent}>>>>>>> ${LABEL_THEIRS}`);
  }
  return out.join("\n");
}

function sideLines(
  json: boolean,
  indent: string,
  key: string,
  entry: Entry,
  comma: string
): string[] {
  if (!entry.present) return [];
  const lines = json
    ? JSON.stringify({ [key]: entry.value }, null, 2)
        .split("\n")
        .slice(1, -1)
        .map((line) => line.slice(2))
    : stringifyYaml({ [key]: entry.value })
        .trimEnd()
        .split("\n");
  if (lines.length > 0) {
    lines[lines.length - 1] += comma;
  }
  return lines.map((line) => `${indent}${line}`);
}
