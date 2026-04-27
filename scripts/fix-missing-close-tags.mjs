#!/usr/bin/env node
/**
 * Fix applied block directives that are missing their close tag.
 * These occur when the body goes all the way to EOF and the migration script
 * couldn't locate the close tag.
 *
 * Usage: node scripts/fix-missing-close-tags.mjs [<dir> ...]
 */
import { readFileSync, writeFileSync, statSync, readdirSync } from "node:fs";
import { resolve, join } from "node:path";

const TYPES = ["llm", "cmr", "fragment", "toc", "var", "i18n"];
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

let fixed = 0;

for (const file of files) {
  const content = readFileSync(file, "utf-8");
  let current = content;
  let changed = false;

  for (const type of TYPES) {
    const openPat = new RegExp(
      `(<!--\\s*<${type}\\b[^>]*?\\bapplied\\b[^>]*?>\\s*-->)([\\s\\S]*?)$`,
      "g"
    );
    const closeTag = `<!-- </${type}> -->`;
    let m;
    while ((m = openPat.exec(current)) !== null) {
      // Find the last open tag and check if there's a matching close tag after it
      const openTag = m[1];
      const startIdx = m.index;
      const afterOpen = startIdx + openTag.length;
      const closeIdx = current.indexOf(closeTag, afterOpen);
      if (closeIdx !== -1) continue; // already has a close tag

      // Append close tag at EOF
      current = current.trimEnd() + `\n${closeTag}\n`;
      changed = true;
      break; // re-run pattern on updated content
    }
  }

  if (changed) {
    if (!DRY_RUN) writeFileSync(file, current);
    console.log(`[${DRY_RUN ? "dry-run" : "fixed"}] ${file.replace("/home/lab/Desktop/chimera-lab.org/", "")}`);
    fixed++;
  }
}

console.log(`\nDone. fixed=${fixed}${DRY_RUN ? " (dry-run)" : ""}`);
