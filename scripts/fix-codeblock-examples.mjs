#!/usr/bin/env node
/**
 * Fix code block examples that still show old CMR and var directive syntax.
 * These are inside fenced code blocks, so the migration script correctly skipped them.
 *
 * Fixes applied:
 *  1. ````html` blocks with `<!-- cmr:<...> -->` syntax → new paired syntax
 *  2. `<!-- var<key;applied> -->` inline in code blocks → resolved value only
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

// Old CMR syntax in html code blocks → new paired syntax
const OLD_CMR_BLOCK =
`\`\`\`html\n<!-- cmr:<group.command[key=value,...]> -->\n<!-- cmr:<group.command;applied> -->\n\`\`\``;
const NEW_CMR_BLOCK =
`\`\`\`html\n<!-- <cmr cmd="group.command[key=value,...]"> --><!-- </cmr> -->\n<!-- <cmr cmd="group.command" applied> -->...content...<!-- </cmr> -->\n\`\`\``;

// Old inline var applied in json code blocks
const OLD_VAR_INLINE = /<!--\s*var<([^;>]+);applied>\s*-->/g;

let fixed = 0;

for (const file of files) {
  const original = readFileSync(file, "utf-8");
  let content = original;

  // Fix 1: CMR code block examples
  content = content.replaceAll(OLD_CMR_BLOCK, NEW_CMR_BLOCK);

  // Fix 2: Old inline var applied directives (any context, including code blocks)
  // Replace `<!-- var<key;applied> -->` with empty string (value already follows inline)
  content = content.replace(OLD_VAR_INLINE, "");

  if (content !== original) {
    if (!DRY_RUN) writeFileSync(file, content);
    console.log(`[${DRY_RUN ? "dry-run" : "fixed"}] ${file.replace("/home/lab/Desktop/chimera-lab.org/", "")}`);
    fixed++;
  }
}

console.log(`\nDone. fixed=${fixed}${DRY_RUN ? " (dry-run)" : ""}`);
