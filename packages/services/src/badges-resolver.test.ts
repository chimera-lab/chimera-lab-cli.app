import type { RepoConfig } from "@chimera-lab/core";
import { describe, expect, it, vi } from "vitest";

describe("BadgesResolver", () => {
  it("returns null when no badges config exists", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return null;
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "version",
      overrides: {},
      layout: "block",
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="version"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).toBeNull();
  });

  it("returns null when badges config is empty", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return { badges: [] };
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "version",
      overrides: {},
      layout: "block",
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="version"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).toBeNull();
  });

  it("resolves a single badge to shields.io markdown", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return {
            badges: [
              { name: "version", provider: "shields.io", message: "1.0.0", color: "blue" },
            ],
          };
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "version",
      overrides: {},
      layout: "block",
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="version"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).not.toBeNull();
    expect(result!.markdown).toBe(
      "![1.0.0](https://img.shields.io/badge/1.0.0-blue)"
    );
    expect(result!.missing).toHaveLength(0);
  });

  it("wraps badge in link when link is set", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return {
            badges: [
              {
                name: "version",
                provider: "shields.io",
                message: "1.0.0",
                color: "blue",
                link: "https://example.com",
              },
            ],
          };
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "version",
      overrides: {},
      layout: "block",
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="version"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).not.toBeNull();
    expect(result!.markdown).toBe(
      "[![1.0.0](https://img.shields.io/badge/1.0.0-blue)](https://example.com)"
    );
  });

  it("resolves comma-separated names to space-joined markdown", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return {
            badges: [
              { name: "version", provider: "shields.io", message: "1.0.0", color: "blue" },
              { name: "license", provider: "shields.io", message: "MIT", color: "green" },
            ],
          };
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "version,license",
      layout: "inline",
      overrides: {},
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="version,license"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).not.toBeNull();
    const parts = result!.markdown.split(" ");
    expect(parts).toHaveLength(2);
    expect(parts[0]).toContain("1.0.0");
    expect(parts[1]).toContain("MIT");
  });

  it("reports missing badge names in result.missing", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return {
            badges: [
              { name: "version", provider: "shields.io", message: "1.0.0" },
            ],
          };
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "version,missing-badge",
      overrides: {},
      layout: "block",
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="version,missing-badge"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).not.toBeNull();
    expect(result!.missing).toContain("missing-badge");
  });

  it("returns null when all names are missing from config", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return {
            badges: [
              { name: "version", provider: "shields.io", message: "1.0.0" },
            ],
          };
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "unknown-badge",
      overrides: {},
      layout: "block",
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="unknown-badge"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).toBeNull();
  });

  it("encodes spaces and hyphens in badge segments", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return {
            badges: [
              {
                name: "greeting",
                provider: "shields.io",
                label: "my-badge",
                message: "Hello World",
                color: "blue",
              },
            ],
          };
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "greeting",
      overrides: {},
      layout: "block",
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="greeting"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).not.toBeNull();
    // spaces → underscores, hyphens → --
    expect(result!.markdown).toContain("Hello_World");
    expect(result!.markdown).toContain("my--badge");
  });

  it("uses custom alt text when alt is set", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return {
            badges: [
              {
                name: "version",
                provider: "shields.io",
                message: "1.0.0",
                color: "blue",
                alt: "custom alt text",
              },
            ],
          };
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "version",
      overrides: {},
      layout: "block",
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="version"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).not.toBeNull();
    expect(result!.markdown).toContain("![custom alt text]");
  });

  it("builds correct query string when style is set", async () => {
    vi.resetModules();

    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return {
            badges: [
              {
                name: "version",
                provider: "shields.io",
                message: "1.0.0",
                color: "blue",
                style: "flat-square",
              },
            ],
          };
        }
      },
    }));

    const { BadgesResolver } = await import("./badges-resolver.js");
    const resolver = new BadgesResolver("/fake/repo");

    const result = await resolver.resolve({
      type: "badges",
      provider: "shields.io",
      name: "version",
      overrides: {},
      layout: "block",
      applied: false,
      line: 1,
      rawOpen: '<!-- <badges provider="shields.io" name="version"> -->',
      rawClose: "<!-- </badges> -->",
      innerContent: "",
    });

    expect(result).not.toBeNull();
    expect(result!.markdown).toContain("?style=flat-square");
  });
});
