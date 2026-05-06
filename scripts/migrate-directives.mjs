#!/usr/bin/env node
/**
 * Migrate template directives from old inline syntax to new paired HTML-like syntax.
 *
 * Old:  <!-- var<key> -->
 *       <!-- var<key;applied> -->value
 *       <!-- llm<prompt> -->
 *       <!-- llm<prompt;applied> -->...body...
 *       <!-- fragment<src> -->
 *       <!-- fragment<file.section@src> -->
 *       <!-- fragment<src;applied> -->...body...
 *       <!-- i18n<ref> -->
 *       <!-- i18n<ref;applied> -->value
 *       <!-- cmr<cmd> -->
 *       <!-- cmr<cmd;applied> -->...body...
 *       <!-- toc -->
 *       <!-- toc;applied -->...body...
 *
 * New:  <!-- <var key="key"> --><!-- </var> -->
 *       <!-- <var key="key" applied> -->value<!-- </var> -->
 *       <!-- <llm prompt="prompt"> --><!-- </llm> -->
 *       <!-- <llm prompt="prompt" applied> -->...body...<!-- </llm> -->
 *       <!-- <fragment src="src"> --><!-- </fragment> -->
 *       <!-- <fragment src="src" mode="section"> --><!-- </fragment> -->
 *       <!-- <i18n ref="ref"> --><!-- </i18n> -->
 *       <!-- <cmr cmd="cmd"> --><!-- </cmr> -->
 *       <!-- <toc> --><!-- </toc> -->
 *       <!-- <toc applied> -->...body...<!-- </toc> -->
 *
 * Usage:
 *   node scripts/migrate-directives.mjs [--dry-run] [<file-or-dir> ...]
 *
 * Skips files that already use the new syntax (contain <!-- <).
 * Skips directives inside fenced code blocks and inline code.
 */

import { readFileSync, writeFileSync, statSync, readdirSync } from "node:fs";
import { resolve, join } from "node:path";

const DRY_RUN = process.argv.includes("--dry-run");
const paths = process.argv.slice(2).filter((a) => a !== "--dry-run");
const targets = paths.length > 0 ? paths.map((p) => resolve(p)) : [process.cwd()];

// Lookahead that terminates a block body: next directive comment or section heading
const BLOCK_END = `(?=\\n<!--\\s*(?:llm|var|fragment|i18n|cmr|toc)[<;\\s]|\\n#{1,6}\\s|$)`;

/**
 * Replace code blocks (fenced + inline) with numbered placeholders so that
 * directives inside examples are not transformed.
 */
function maskCodeBlocks(content) {
  const masks = [];

  // Fenced code blocks: ```...```
  const masked = content.replace(/(`{3,}[\s\S]*?`{3,})/g, (match) => {
    masks.push(match);
    return `\x00MASK${masks.length - 1}\x00`;
  });

  // Inline code: `...`
  const masked2 = masked.replace(/(`[^`\n]+`)/g, (match) => {
    masks.push(match);
    return `\x00MASK${masks.length - 1}\x00`;
  });

  return { masked: masked2, masks };
}

function unmaskCodeBlocks(content, masks) {
  return content.replace(/\x00MASK(\d+)\x00/g, (_, i) => masks[Number(i)]);
}

/**
 * Parse old fragment source string to extract optional mode and real src.
 * Old mode-prefix format: `file.section@./path`, `file.content@./path`, `file.header@./path`
 * Submodule/github prefixes are part of src and carry no embedded mode.
 */
function parseFragmentSrc(rawSrc) {
  const modeMatch = rawSrc.match(/^file\.(section|content|header)@(.+)$/);
  if (modeMatch) {
    return { src: modeMatch[2], mode: modeMatch[1] };
  }
  return { src: rawSrc, mode: null };
}

function migrateContent(content) {
  const { masked, masks } = maskCodeBlocks(content);
  let result = masked;

  // ── VAR ──────────────────────────────────────────────────────────────────
  // Applied: <!-- var<KEY;applied> -->VALUE  (value on same line, no close tag expected)
  result = result.replace(
    /<!--\s*var<([^;>]+);applied>\s*-->(.*)/g,
    (_, key, value) => `<!-- <var key="${key}" applied> -->${value}<!-- </var> -->`
  );
  // Pending: <!-- var<KEY> -->
  result = result.replace(
    /<!--\s*var<([^;>]+)>\s*-->/g,
    (_, key) => `<!-- <var key="${key}"> --><!-- </var> -->`
  );

  // ── I18N ─────────────────────────────────────────────────────────────────
  // Applied: <!-- i18n<REF;applied> -->VALUE
  result = result.replace(
    /<!--\s*i18n<([^;>]+);applied>\s*-->(.*)/g,
    (_, ref, value) => `<!-- <i18n ref="${ref}" applied> -->${value}<!-- </i18n> -->`
  );
  // Pending
  result = result.replace(
    /<!--\s*i18n<([^;>]+)>\s*-->/g,
    (_, ref) => `<!-- <i18n ref="${ref}"> --><!-- </i18n> -->`
  );

  // ── LLM ──────────────────────────────────────────────────────────────────
  // Applied: <!-- llm<PROMPT;applied> -->...BODY...
  result = result.replace(
    new RegExp(`<!--\\s*llm<([^;>]+);applied>\\s*-->([\\s\\S]*?)${BLOCK_END}`, "g"),
    (_, prompt, body) => `<!-- <llm prompt="${prompt}" applied> -->${body}<!-- </llm> -->`
  );
  // Pending
  result = result.replace(
    /<!--\s*llm<([^;>]+)>\s*-->/g,
    (_, prompt) => `<!-- <llm prompt="${prompt}"> --><!-- </llm> -->`
  );

  // ── FRAGMENT ─────────────────────────────────────────────────────────────
  // Applied with explicit mode prefix in src: <!-- fragment<file.MODE@SRC;applied> -->BODY
  result = result.replace(
    new RegExp(`<!--\\s*fragment<([^;>]+);applied>\\s*-->([\\s\\S]*?)${BLOCK_END}`, "g"),
    (_, rawSrc, body) => {
      const { src, mode } = parseFragmentSrc(rawSrc);
      const modeAttr = mode ? ` mode="${mode}"` : "";
      return `<!-- <fragment src="${src}"${modeAttr} applied> -->${body}<!-- </fragment> -->`;
    }
  );
  // Pending with mode
  result = result.replace(
    /<!--\s*fragment<([^;>]+)>\s*-->/g,
    (_, rawSrc) => {
      const { src, mode } = parseFragmentSrc(rawSrc);
      const modeAttr = mode ? ` mode="${mode}"` : "";
      return `<!-- <fragment src="${src}"${modeAttr}> --><!-- </fragment> -->`;
    }
  );

  // ── CMR ──────────────────────────────────────────────────────────────────
  // Applied: <!-- cmr<CMD;applied> -->...BODY...
  result = result.replace(
    new RegExp(`<!--\\s*cmr<([^;>]+);applied>\\s*-->([\\s\\S]*?)${BLOCK_END}`, "g"),
    (_, cmd, body) => `<!-- <cmr cmd="${cmd}" applied> -->${body}<!-- </cmr> -->`
  );
  // Pending
  result = result.replace(
    /<!--\s*cmr<([^;>]+)>\s*-->/g,
    (_, cmd) => `<!-- <cmr cmd="${cmd}"> --><!-- </cmr> -->`
  );

  // ── TOC ──────────────────────────────────────────────────────────────────
  // Applied: <!-- toc;applied -->...BODY...
  result = result.replace(
    new RegExp(`<!--\\s*toc;applied\\s*-->([\\s\\S]*?)${BLOCK_END}`, "g"),
    (_, body) => `<!-- <toc applied> -->${body}<!-- </toc> -->`
  );
  // Pending: <!-- toc -->
  result = result.replace(/<!--\s*toc\s*-->/g, () => `<!-- <toc> --><!-- </toc> -->`);

  const changed = result !== masked;
  return { content: unmaskCodeBlocks(result, masks), changed };
}

// Recursively collect .md files under a directory
function collectMdFiles(dir) {
  const SKIP_DIRS = new Set(["node_modules", ".git", ".pnpm", ".cache"]);
  const results = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (SKIP_DIRS.has(entry.name)) continue;
    const full = join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectMdFiles(full));
    } else if (entry.isFile() && entry.name.endsWith(".md")) {
      results.push(full);
    }
  }
  return results;
}

// Collect all .md files from each target path
const files = targets.flatMap((target) => {
  try {
    const stat = statSync(target);
    if (stat.isFile()) return [target];
    if (stat.isDirectory()) return collectMdFiles(target);
  } catch {
    // ignore
  }
  return [];
});

let migrated = 0;
let skipped = 0;
let alreadyNew = 0;

for (const file of files) {
  const original = readFileSync(file, "utf-8");

  // Skip files that already contain new-style directives exclusively
  // (heuristic: no old-style patterns present)
  const hasOld = /<!--\s*(?:var|llm|fragment|i18n|cmr|toc)[<;]/.test(original) ||
    /<!--\s*toc\s*-->/.test(original);

  if (!hasOld) {
    alreadyNew++;
    continue;
  }

  const { content, changed } = migrateContent(original);

  if (!changed) {
    skipped++;
    continue;
  }

  if (DRY_RUN) {
    console.log(`[dry-run] would migrate: ${file}`);
  } else {
    writeFileSync(file, content);
    console.log(`[migrated] ${file}`);
  }
  migrated++;
}

console.log();
console.log(`Done. migrated=${migrated}  skipped=${skipped}  already-new=${alreadyNew}`);
if (DRY_RUN) console.log("(dry-run — no files written)");
