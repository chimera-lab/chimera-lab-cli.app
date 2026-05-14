/**
 * Tests for resolveLinkDirectives
 */

import { describe, it, expect } from "vitest";
import { resolveLinkDirectives } from "./link-directive-resolver.js";
import { parseLinkDirectives } from "@chimera-lab/core";

// ─── Test helpers ─────────────────────────────────────────────────────────────

function make(attrs: string, inner = ""): string {
  const open = `<!-- <link ${attrs}> -->`;
  const close = `<!-- </link> -->`;
  return `${open}${inner}${close}`;
}

// ─── Tests ────────────────────────────────────────────────────────────────────

describe("resolveLinkDirectives", () => {
  const vars: Record<string, string> = {
    "org.contacts.email.security": "security@chimera-lab.com",
    "org.name": "Chimera LAB",
    "org.phone": "+1234567890",
    "repo.url": "https://chimera-lab.com",
  };

  // 1. Basic mailto link
  it("resolves a mailto link", () => {
    const directive = make(`link="org.contacts.email.security" type="mailto" text="Contact"`);
    const nodes = parseLinkDirectives(directive);
    const result = resolveLinkDirectives(nodes, vars, directive);
    expect(result).toContain("[Contact](mailto:security@chimera-lab.com)");
  });

  // 2. tel link (type prefix applied to value)
  it("resolves a tel link with type prefix", () => {
    const directive = make(`link="org.phone" type="tel" text="Call us"`);
    const nodes = parseLinkDirectives(directive);
    const result = resolveLinkDirectives(nodes, vars, directive);
    expect(result).toContain("[Call us](tel:+1234567890)");
  });

  // 3. No type (bare URL)
  it("resolves a bare URL with no type", () => {
    const directive = make(`link="repo.url" text="Visit us"`);
    const nodes = parseLinkDirectives(directive);
    const result = resolveLinkDirectives(nodes, vars, directive);
    expect(result).toContain("[Visit us](https://chimera-lab.com)");
  });

  // 4. Text as literal string
  it("uses literal text when text does not contain a dot", () => {
    const directive = make(`link="org.contacts.email.security" type="mailto" text="Write to us"`);
    const nodes = parseLinkDirectives(directive);
    const result = resolveLinkDirectives(nodes, vars, directive);
    expect(result).toContain("[Write to us](mailto:security@chimera-lab.com)");
  });

  // 5. Text as var key (contains ".")
  it("treats text as a var key when it contains a dot", () => {
    const directive = make(`link="org.contacts.email.security" type="mailto" text="org.name"`);
    const nodes = parseLinkDirectives(directive);
    const result = resolveLinkDirectives(nodes, vars, directive);
    expect(result).toContain("[Chimera LAB](mailto:security@chimera-lab.com)");
  });

  // 6. Icon prefix
  it("prepends icon to display text", () => {
    const directive = make(
      `link="org.contacts.email.security" type="mailto" text="Security Contact" icon=":link:"`
    );
    const nodes = parseLinkDirectives(directive);
    const result = resolveLinkDirectives(nodes, vars, directive);
    expect(result).toContain("[:link: Security Contact](mailto:security@chimera-lab.com)");
  });

  // 7. Empty content on first pass (no innerContent) → still produces link inside wrapper
  it("produces markdown link even when innerContent is empty", () => {
    const directive = make(`link="org.contacts.email.security" type="mailto" text="Contact"`);
    const nodes = parseLinkDirectives(directive);
    expect(nodes[0]!.innerContent).toBe("");
    const result = resolveLinkDirectives(nodes, vars, directive);
    expect(result).toContain("[Contact](mailto:security@chimera-lab.com)");
    // Wrapper tags still present
    expect(result).toContain("<!-- </link> -->");
  });

  // 8. Idempotency: second resolve call returns same string
  it("is idempotent on second resolve", () => {
    const directive = make(
      `link="org.contacts.email.security" type="mailto" text=":link: Security Contact"`
    );
    const nodes1 = parseLinkDirectives(directive);
    const first = resolveLinkDirectives(nodes1, vars, directive);
    const nodes2 = parseLinkDirectives(first);
    const second = resolveLinkDirectives(nodes2, vars, first);
    expect(second).toBe(first);
  });

  // 9. Wrapper preservation: re-parse output → same number of LinkNodes
  it("preserves wrapper so re-parsing yields same node count", () => {
    const directive = make(`link="org.contacts.email.security" type="mailto" text="Contact"`);
    const nodes = parseLinkDirectives(directive);
    const result = resolveLinkDirectives(nodes, vars, directive);
    const reparsed = parseLinkDirectives(result);
    expect(reparsed).toHaveLength(nodes.length);
  });

  // 10. Multiple directives in one document
  it("resolves multiple directives in a single document", () => {
    const doc = [
      make(`link="org.contacts.email.security" type="mailto" text="Security"`),
      "\n\nSome text in between\n\n",
      make(`link="repo.url" text="Website"`),
    ].join("");

    const nodes = parseLinkDirectives(doc);
    expect(nodes).toHaveLength(2);
    const result = resolveLinkDirectives(nodes, vars, doc);
    expect(result).toContain("[Security](mailto:security@chimera-lab.com)");
    expect(result).toContain("[Website](https://chimera-lab.com)");
  });

  // Acceptance criteria: exact output format
  it("matches the acceptance criteria output format", () => {
    const directive = `<!-- <link link="org.contacts.email.security" type="mailto" text=":link: Security Contact"> --><!-- </link> -->`;
    const nodes = parseLinkDirectives(directive);
    const result = resolveLinkDirectives(nodes, vars, directive);
    expect(result).toContain("[:link: Security Contact](mailto:security@chimera-lab.com)");
    expect(result).toContain("applied");
  });
});
