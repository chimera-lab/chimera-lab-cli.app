/**
 * Tests for VarResolver.
 *
 * All resolution steps are tested in isolation: each test constructs a
 * VarResolver with minimal mocked dependencies and asserts the expected output.
 */

import { describe, expect, it, vi } from "vitest";
import { VarResolver, parseGitHubRemote } from "./var-resolver.js";
import type { ResolvedSettings } from "./config-resolver.js";
import type { RepoMetadata } from "@chimera-lab/core";

// ── Helpers ───────────────────────────────────────────────────────────────────

function makeConfig(overrides: Partial<ResolvedSettings> = {}): ResolvedSettings {
  return {
    repoPath: "/org/my-repo",
    orgPath: "/org",
    orgSettings: null,
    repoSettings: null,
    effective: {},
    trace: {
      template: "default",
      validation: "default",
      validationRuleConfig: "default",
      validationDisabledRules: "default",
      llmHeaderPrompts: "default",
      displayColors: "default",
      vars: "default",
      badges: "default",
      patterns: "default",
      classification: "default",
      classificationScheme: "default",
    },
    ...overrides,
  };
}

function makeResolver(
  opts: {
    repoPath?: string;
    config?: Partial<ResolvedSettings>;
    meta?: RepoMetadata | null;
    orgMeta?: RepoMetadata | null;
    remoteUrl?: string | null;
    onWarn?: (field: string, options?: { source?: string }) => void;
  } = {}
): VarResolver {
  return new VarResolver(
    opts.repoPath ?? "/org/my-repo",
    makeConfig(opts.config ?? {}),
    opts.meta ?? null,
    opts.orgMeta ?? null,
    opts.remoteUrl ?? null,
    opts.onWarn
  );
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe("VarResolver", () => {
  // ── Step 1: Basename defaults ──────────────────────────────────────────────
  describe("Step 1: basename defaults", () => {
    it("uses basename of repoPath for repo.name", () => {
      const vars = makeResolver({ repoPath: "/org/my-repo" }).resolve();
      expect(vars["repo.name"]).toBe("my-repo");
    });

    it("uses basename of orgPath for org.name when orgPath present", () => {
      const vars = makeResolver({ config: { orgPath: "/home/user/my-org" } }).resolve();
      expect(vars["org.name"]).toBe("my-org");
    });

    it("uses basename of repoPath for org.name when orgPath is null", () => {
      const vars = makeResolver({
        repoPath: "/home/user/my-repo",
        config: { orgPath: null },
      }).resolve();
      expect(vars["org.name"]).toBe("my-repo");
    });

    it("sets org.year to current year when no metadata", () => {
      const vars = makeResolver().resolve();
      expect(vars["org.year"]).toBe(String(new Date().getFullYear()));
    });
  });

  // ── org.year from createdAt ────────────────────────────────────────────────
  describe("org.year", () => {
    it("uses year from createdAt ISO string", () => {
      const vars = makeResolver({
        meta: { createdAt: "2019-03-15T00:00:00Z" } as RepoMetadata,
      }).resolve();
      expect(vars["org.year"]).toBe("2019");
    });

    it("falls back to current year when createdAt is not a valid date", () => {
      const vars = makeResolver({
        meta: { createdAt: "not-a-date" } as RepoMetadata,
      }).resolve();
      expect(vars["org.year"]).toBe(String(new Date().getFullYear()));
    });

    it("falls back to current year when createdAt is empty string", () => {
      const vars = makeResolver({
        meta: { createdAt: "" } as RepoMetadata,
      }).resolve();
      expect(vars["org.year"]).toBe(String(new Date().getFullYear()));
    });
  });

  // ── Step 2: Repo meta typed fields ────────────────────────────────────────
  describe("Step 2: repo meta typed fields", () => {
    it("overrides repo.name from meta.repo.name", () => {
      const vars = makeResolver({
        meta: { repo: { name: "custom-name" } } as RepoMetadata,
      }).resolve();
      expect(vars["repo.name"]).toBe("custom-name");
    });

    it("sets repo.type from meta.repo.type", () => {
      const vars = makeResolver({
        meta: { repo: { type: "app" } } as RepoMetadata,
      }).resolve();
      expect(vars["repo.type"]).toBe("app");
    });

    it("does not set repo.type when meta.repo.type is absent", () => {
      const vars = makeResolver({ meta: { repo: {} } as RepoMetadata }).resolve();
      expect(vars["repo.type"]).toBeUndefined();
    });
  });

  // ── Step 3: repo.description ──────────────────────────────────────────────
  describe("Step 3: repo.description", () => {
    it("sets repo.description from meta.description", () => {
      const vars = makeResolver({
        meta: { description: "A great project" } as RepoMetadata,
      }).resolve();
      expect(vars["repo.description"]).toBe("A great project");
    });

    it("trims whitespace from description", () => {
      const vars = makeResolver({
        meta: { description: "  trimmed  " } as RepoMetadata,
      }).resolve();
      expect(vars["repo.description"]).toBe("trimmed");
    });

    it("warns when meta is null (description absent)", () => {
      const onWarn = vi.fn();
      makeResolver({ meta: null, onWarn }).resolve();
      expect(onWarn).toHaveBeenCalledWith("description", { source: "rendering" });
    });

    it("warns when meta.description is whitespace-only", () => {
      const onWarn = vi.fn();
      makeResolver({ meta: { description: "   " } as RepoMetadata, onWarn }).resolve();
      expect(onWarn).toHaveBeenCalledWith("description", { source: "rendering" });
    });

    it("does not warn when meta.description is non-empty", () => {
      const onWarn = vi.fn();
      makeResolver({
        meta: { description: "A great project" } as RepoMetadata,
        onWarn,
      }).resolve();
      expect(onWarn).not.toHaveBeenCalledWith("description", expect.anything());
    });
  });

  // ── Step 4: repo.tagline ──────────────────────────────────────────────────
  describe("Step 4: repo.tagline from tags", () => {
    it("sets repo.tagline from first 3 tags joined by ·", () => {
      const vars = makeResolver({
        meta: { tags: ["a", "b", "c", "d"] } as RepoMetadata,
      }).resolve();
      expect(vars["repo.tagline"]).toBe("a · b · c");
    });

    it("uses all tags when fewer than 3", () => {
      const vars = makeResolver({
        meta: { tags: ["x", "y"] } as RepoMetadata,
      }).resolve();
      expect(vars["repo.tagline"]).toBe("x · y");
    });

    it("warns when tags is absent", () => {
      const onWarn = vi.fn();
      makeResolver({ meta: null, onWarn }).resolve();
      expect(onWarn).toHaveBeenCalledWith("tags", { source: "rendering" });
    });

    it("warns when tags is an empty array", () => {
      const onWarn = vi.fn();
      makeResolver({ meta: { tags: [] } as RepoMetadata, onWarn }).resolve();
      expect(onWarn).toHaveBeenCalledWith("tags", { source: "rendering" });
    });

    it("does not warn when tags are present", () => {
      const onWarn = vi.fn();
      makeResolver({ meta: { tags: ["tag1"] } as RepoMetadata, onWarn }).resolve();
      expect(onWarn).not.toHaveBeenCalledWith("tags", expect.anything());
    });
  });

  // ── Step 5: org.name from repo meta passthrough ───────────────────────────
  describe("Step 5: org.name from repo meta passthrough", () => {
    it("overrides org.name from meta[org][name]", () => {
      const meta = { org: { name: "from-meta" } } as RepoMetadata;
      const vars = makeResolver({ meta }).resolve();
      expect(vars["org.name"]).toBe("from-meta");
    });

    it("ignores meta[org] when name is not a string", () => {
      const meta = { org: { name: 42 } } as unknown as RepoMetadata;
      const vars = makeResolver({
        meta,
        config: { orgPath: "/org" },
      }).resolve();
      // Should stay as basename of orgPath
      expect(vars["org.name"]).toBe("org");
    });
  });

  // ── Step 6: org.name from org meta passthrough ────────────────────────────
  describe("Step 6: org.name from org meta passthrough", () => {
    it("uses orgMeta[org][name] when org.name is still basename of orgPath", () => {
      const orgMeta = { org: { name: "real-org-name" } } as RepoMetadata;
      const vars = makeResolver({
        config: { orgPath: "/home/user/my-org" },
        orgMeta,
      }).resolve();
      expect(vars["org.name"]).toBe("real-org-name");
    });

    it("does not use orgMeta when org.name was already overridden by repo meta", () => {
      const meta = { org: { name: "repo-org" } } as RepoMetadata;
      const orgMeta = { org: { name: "org-level" } } as RepoMetadata;
      const vars = makeResolver({
        config: { orgPath: "/home/user/my-org" },
        meta,
        orgMeta,
      }).resolve();
      // Step 5 sets org.name = "repo-org"; Step 6 condition fails since "repo-org" ≠ "my-org"
      expect(vars["org.name"]).toBe("repo-org");
    });
  });

  // ── Step 7: org identity from config ──────────────────────────────────────
  describe("Step 7: org identity from config", () => {
    it("sets org.name from orgSettings.org.name", () => {
      const vars = makeResolver({
        config: { orgSettings: { org: { name: "org-config-name" } } },
      }).resolve();
      expect(vars["org.name"]).toBe("org-config-name");
    });

    it("sets org.slogan from orgSettings.org.slogan", () => {
      const vars = makeResolver({
        config: { orgSettings: { org: { slogan: "Our slogan" } } },
      }).resolve();
      expect(vars["org.slogan"]).toBe("Our slogan");
    });

    it("repo config overrides org config for org.name", () => {
      const vars = makeResolver({
        config: {
          orgSettings: { org: { name: "org-name" } },
          repoSettings: { org: { name: "repo-override" } },
        },
      }).resolve();
      expect(vars["org.name"]).toBe("repo-override");
    });

    it("repo config overrides org config for org.slogan", () => {
      const vars = makeResolver({
        config: {
          orgSettings: { org: { slogan: "org-slogan" } },
          repoSettings: { org: { slogan: "repo-slogan" } },
        },
      }).resolve();
      expect(vars["org.slogan"]).toBe("repo-slogan");
    });
  });

  // ── Step 8: git remote ────────────────────────────────────────────────────
  describe("Step 8: git remote", () => {
    it("sets repo.remote from remoteUrl", () => {
      const vars = makeResolver({
        remoteUrl: "git@github.com:owner/my-repo.git",
      }).resolve();
      expect(vars["repo.remote"]).toBe("git@github.com:owner/my-repo.git");
    });

    it("sets repo.owner and repo.url from SSH GitHub remote", () => {
      const vars = makeResolver({
        remoteUrl: "git@github.com:acme/my-repo.git",
      }).resolve();
      expect(vars["repo.owner"]).toBe("acme");
      expect(vars["repo.url"]).toBe("https://github.com/acme/my-repo");
    });

    it("sets repo.owner and repo.url from HTTPS GitHub remote", () => {
      const vars = makeResolver({
        remoteUrl: "https://github.com/acme/my-repo.git",
      }).resolve();
      expect(vars["repo.owner"]).toBe("acme");
      expect(vars["repo.url"]).toBe("https://github.com/acme/my-repo");
    });

    it("sets repo.remote but not repo.owner for non-GitHub remote", () => {
      const vars = makeResolver({
        remoteUrl: "https://gitlab.com/acme/my-repo.git",
      }).resolve();
      expect(vars["repo.remote"]).toBe("https://gitlab.com/acme/my-repo.git");
      expect(vars["repo.owner"]).toBeUndefined();
      expect(vars["repo.url"]).toBeUndefined();
    });

    it("does not set repo.remote when remoteUrl is null", () => {
      const vars = makeResolver({ remoteUrl: null }).resolve();
      expect(vars["repo.remote"]).toBeUndefined();
    });

    it("does not set repo.owner or repo.url when remoteUrl is null", () => {
      const vars = makeResolver({ remoteUrl: null }).resolve();
      expect(vars["repo.owner"]).toBeUndefined();
      expect(vars["repo.url"]).toBeUndefined();
    });
  });

  // ── Step 9: effective.vars ────────────────────────────────────────────────
  describe("Step 9: effective.vars", () => {
    it("adds var.<key> for each effective var", () => {
      const vars = makeResolver({
        config: { effective: { vars: [{ key: "mykey", value: "myval" }] } },
      }).resolve();
      expect(vars["var.mykey"]).toBe("myval");
    });

    it("adds bare dotted key for vars whose key contains a dot", () => {
      const vars = makeResolver({
        config: {
          effective: { vars: [{ key: "org.contacts.email", value: "a@b.com" }] },
        },
      }).resolve();
      expect(vars["var.org.contacts.email"]).toBe("a@b.com");
      expect(vars["org.contacts.email"]).toBe("a@b.com");
    });

    it("bare dotted passthrough works for deeply nested keys", () => {
      const vars = makeResolver({
        config: {
          effective: { vars: [{ key: "org.contacts.email.security", value: "sec@example.com" }] },
        },
      }).resolve();
      expect(vars["var.org.contacts.email.security"]).toBe("sec@example.com");
      expect(vars["org.contacts.email.security"]).toBe("sec@example.com");
    });

    it("does not add bare key when key has no dots", () => {
      const vars = makeResolver({
        config: { effective: { vars: [{ key: "simplekey", value: "val" }] } },
      }).resolve();
      expect(vars["simplekey"]).toBeUndefined();
      expect(vars["var.simplekey"]).toBe("val");
    });

    it("converts non-string values to string", () => {
      const vars = makeResolver({
        config: { effective: { vars: [{ key: "count", value: 42 }] } },
      }).resolve();
      expect(vars["var.count"]).toBe("42");
    });

    it("skips null values", () => {
      const vars = makeResolver({
        config: { effective: { vars: [{ key: "empty", value: null }] } },
      }).resolve();
      expect(vars["var.empty"]).toBeUndefined();
    });
  });
});

// ── parseGitHubRemote ─────────────────────────────────────────────────────────

describe("parseGitHubRemote", () => {
  it("parses SSH remote with .git suffix", () => {
    expect(parseGitHubRemote("git@github.com:owner/repo.git")).toEqual({
      owner: "owner",
      repo: "repo",
    });
  });

  it("parses HTTPS remote with .git suffix", () => {
    expect(parseGitHubRemote("https://github.com/owner/repo.git")).toEqual({
      owner: "owner",
      repo: "repo",
    });
  });

  it("parses HTTPS remote without .git suffix", () => {
    expect(parseGitHubRemote("https://github.com/owner/repo")).toEqual({
      owner: "owner",
      repo: "repo",
    });
  });

  it("parses SSH remote without .git suffix", () => {
    expect(parseGitHubRemote("git@github.com:owner/repo")).toEqual({
      owner: "owner",
      repo: "repo",
    });
  });

  it("returns null for GitLab URL", () => {
    expect(parseGitHubRemote("https://gitlab.com/owner/repo.git")).toBeNull();
  });

  it("returns null for arbitrary string", () => {
    expect(parseGitHubRemote("not-a-url")).toBeNull();
  });

  it("handles org with hyphen in name", () => {
    expect(parseGitHubRemote("git@github.com:chimera-lab/my-repo.git")).toEqual({
      owner: "chimera-lab",
      repo: "my-repo",
    });
  });
});
