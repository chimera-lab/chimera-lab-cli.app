#!/usr/bin/env node
/**
 * Fix remaining old directive syntax that escaped the main migration:
 *
 * 1. `<!-- cmr:<CMD> -->` (with colon) outside code fences → new paired syntax
 * 2. `<!-- var<KEY> -->` inside code fences (bash/json code blocks in templates) → new syntax
 * 3. `<!-- var<org.name> -->` in JSON code block examples → new syntax
 *
 * Note: Directives INSIDE code blocks that are live template directives (not doc examples)
 * must also be migrated. This script handles those.
 */
import { readFileSync, writeFileSync, statSync, readdirSync } from "node:fs";
import { resolve, join } from "node:path";

const DRY_RUN = process.argv.includes("--dry-run");
const paths = process.argv.slice(2).filter((a) => a !== "--dry-run");
const targets = paths.length > 0 ? paths.map((p) => resolve(p)) : [process.cwd()];
const SKIP_DIRS = new Set(["node_modules", ".git", ".pnpm", ".cache"]);

function collectMdFiles(dir) {
  const results = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (SKIP_DIRS.has(entry.name)) continue;
    const full = join(dir, entry.name);
    if (entry.isDirectory()) results.push(...collectMdFiles(full));
    else if (entry.isFile() && entry.name.endsWith(".md")) results.push(full);
  }
  return results;
}

const files = targets.flatMap((target) => {
  try {
    const stat = statSync(target);
    if (stat.isFile()) return [target];
    if (stat.isDirectory()) return collectMdFiles(target);
  } catch { /* ignore */ }
  return [];
});

/**
 * Fix 1: `<!-- cmr:<CMD> -->` outside fences → `<!-- <cmr cmd="CMD"> --><!-- </cmr> -->`
 * This is the colon-prefix variant that the original migration script missed.
 */
function fixCmrColonPending(content) {
  // cmr with colon before cmd, no ;applied
  return content.replace(/<!--\s*cmr:<([^;>\n]+)>\s*-->/g, (_, cmd) => {
    return `<!-- <cmr cmd="${cmd}"> --><!-- </cmr> -->`;
  });
}

/**
 * Fix 2: var directives inside code blocks (template files).
 * `<!-- var<KEY> -->` → `<!-- <var key="KEY"> --><!-- </var> -->`
 * `<!-- var<KEY;applied> -->VALUE` → `<!-- <var key="KEY" applied> -->VALUE<!-- </var> -->`
 * These are live template directives, not documentation examples.
 */
function fixVarInCodeBlocks(content) {
  // Applied var inside code block context (no real "close" from migration)
  let result = content.replace(
    /<!--\s*var<([^;>\n]+);applied>\s*-->(.*)/g,
    (_, key, val) => `<!-- <var key="${key}" applied> -->${val}<!-- </var> -->`
  );
  // Pending var
  result = result.replace(
    /<!--\s*var<([^;>\n]+)>\s*-->/g,
    (_, key) => `<!-- <var key="${key}"> --><!-- </var> -->`
  );
  return result;
}

let fixed = 0;

for (const file of files) {
  const original = readFileSync(file, "utf-8");
  let content = original;

  content = fixCmrColonPending(content);
  content = fixVarInCodeBlocks(content);

  if (content !== original) {
    if (!DRY_RUN) writeFileSync(file, content);
    console.log(`[${DRY_RUN ? "dry-run" : "fixed"}] ${file.replace("/home/lab/Desktop/chimera-lab.org/", "")}`);
    fixed++;
  }
}

console.log(`\nDone. fixed=${fixed}${DRY_RUN ? " (dry-run)" : ""}`);
