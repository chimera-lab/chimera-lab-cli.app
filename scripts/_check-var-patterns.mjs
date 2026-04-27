#!/usr/bin/env node
// Check var patterns in DEVELOPMENT.md files inside code blocks
import { readFileSync, readdirSync, statSync } from "node:fs";
import { execSync } from "node:child_process";

const files = execSync('find /home/lab/Desktop/chimera-lab.org -name "DEVELOPMENT.md" -not -path "*/node_modules/*"', {maxBuffer: 50*1024*1024}).toString().trim().split('\n').filter(Boolean);

const OLD_VAR = /<!--\s*var<([^>]+)>\s*-->/g;
const patterns = new Set();

for (const f of files) {
  try {
    const c = readFileSync(f, 'utf-8');
    for (const m of c.matchAll(OLD_VAR)) {
      patterns.add(m[0]);
    }
  } catch {}
}

console.log('Unique old var patterns found:');
for (const p of [...patterns].sort()) {
  console.log(' ', p);
}
