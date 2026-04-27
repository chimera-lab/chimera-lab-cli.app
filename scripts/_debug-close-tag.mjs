#!/usr/bin/env node
import { readFileSync } from "node:fs";

const content = readFileSync(
  "/home/lab/Desktop/chimera-lab.org/template.topic/app.template/README.md",
  "utf-8"
);

// Check the raw bytes near the end
const last200 = content.slice(-200);
console.log("--- last 200 chars ---");
console.log(JSON.stringify(last200));
console.log("");

// Test applied open tag pattern
const type = "llm";
const openPat = new RegExp(
  `<!--\\s*<${type}\\b[^>]*?\\bapplied\\b[^>]*?>\\s*-->`,
  "g"
);

let m;
while ((m = openPat.exec(content)) !== null) {
  console.log("match at index", m.index);
  console.log("matched:", JSON.stringify(m[0]));
  const closeTag = `<!-- </${type}> -->`;
  const closeIdx = content.indexOf(closeTag, m.index + m[0].length);
  console.log("closeIdx:", closeIdx);
}
