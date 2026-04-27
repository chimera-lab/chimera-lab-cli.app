#!/usr/bin/env node
// Audit all remaining old-syntax occurrences with context
import { readFileSync } from "node:fs";
import { execSync } from "node:child_process";

const allMd = execSync('find /home/lab/Desktop/chimera-lab.org -name "*.md" -not -path "*/node_modules/*"', {maxBuffer: 50*1024*1024}).toString().trim().split('\n').filter(Boolean);

const OLD_PATTERNS = [
  /<!--\s*var<[^>]+>\s*-->/,
  /<!--\s*llm<[^>]+>\s*-->/,
  /<!--\s*cmr:<[^>]+>\s*-->/,
  /<!--\s*fragment<[^>]+>\s*-->/,
  /<!--\s*i18n<[^>]+>\s*-->/,
];

for (const f of allMd) {
  try {
    const lines = readFileSync(f, 'utf-8').split('\n');
    let inFence = false;
    for (let i = 0; i < lines.length; i++) {
      const l = lines[i];
      if (l.trimStart().startsWith('```')) inFence = !inFence;
      if (OLD_PATTERNS.some(p => p.test(l))) {
        const short = f.replace('/home/lab/Desktop/chimera-lab.org/', '');
        console.log(`${short}:${i+1} [fence=${inFence}] ${l.trim().slice(0, 100)}`);
      }
    }
  } catch {}
}
