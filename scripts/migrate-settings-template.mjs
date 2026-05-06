#!/usr/bin/env node
/**
 * Migrate legacy `settings.json → template` field to `meta.json → repo.template`.
 *
 * For each repository directory passed as arguments (or current directory),
 * if settings.json contains a top-level `template` field:
 *   1. Read meta.json
 *   2. Set meta.json `repo.template` to the value (if not already set)
 *   3. Remove `template` from settings.json
 *
 * Usage:
 *   node scripts/migrate-settings-template.mjs [<repo-dir> ...]
 */

import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { join, resolve } from "node:path";

const dirs = process.argv.slice(2).length > 0
  ? process.argv.slice(2).map((d) => resolve(d))
  : [process.cwd()];

let migrated = 0;
let skipped = 0;

for (const dir of dirs) {
  const settingsPath = join(dir, ".chimera-lab", "settings.json");
  const metaPath = join(dir, ".chimera-lab", "meta.json");

  if (!existsSync(settingsPath)) {
    console.log(`[skip] ${dir} — no settings.json`);
    skipped++;
    continue;
  }

  const settings = JSON.parse(readFileSync(settingsPath, "utf-8"));

  if (!settings.template) {
    console.log(`[skip] ${dir} — settings.json has no 'template' field`);
    skipped++;
    continue;
  }

  const templateValue = settings.template;

  // Read or init meta.json
  const meta = existsSync(metaPath)
    ? JSON.parse(readFileSync(metaPath, "utf-8"))
    : {};

  const repoAlreadySet = meta.repo?.template;

  if (!repoAlreadySet) {
    meta.repo = { ...(meta.repo ?? {}), template: templateValue };
    writeFileSync(metaPath, JSON.stringify(meta, null, 2) + "\n", "utf-8");
    console.log(`[meta] ${dir} — set meta.json repo.template = "${templateValue}"`);
  } else {
    console.log(`[meta] ${dir} — meta.json repo.template already set, leaving as-is`);
  }

  // Remove template from settings.json
  delete settings.template;
  writeFileSync(settingsPath, JSON.stringify(settings, null, 2) + "\n", "utf-8");
  console.log(`[settings] ${dir} — removed 'template' from settings.json`);

  migrated++;
}

console.log(`\nDone. Migrated: ${migrated}, Skipped: ${skipped}`);
