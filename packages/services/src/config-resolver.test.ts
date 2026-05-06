import { describe, expect, it, vi } from "vitest";

describe("ConfigResolver", () => {
  it("prioritizes repo template over org template", async () => {
    vi.resetModules();

    vi.doMock("node:fs", () => ({ existsSync: () => true }));
    vi.doMock("./path-resolver.js", () => ({
      getPathResolver: () => ({
        getRepoPath: async () => "/repo",
        getOrgPath: async () => "/org",
      }),
    }));
    vi.doMock("./settings-service.js", () => ({
      SettingsService: class {
        loadSettings() {
          return { template: "repo.template" };
        }
        loadMetadata() {
          return null;
        }
      },
    }));
    vi.doMock("./json-io.js", () => ({
      readValidatedJsonFile: () => ({ data: { template: "org.template" } }),
    }));

    const { ConfigResolver } = await import("./config-resolver.js");
    const resolver = new ConfigResolver();

    const result = await resolver.resolve();

    expect(result.effective.template).toBe("repo.template");
    expect(result.trace.template).toBe("repo");
  });

  it("uses org template when repo template is not set", async () => {
    vi.resetModules();

    vi.doMock("node:fs", () => ({ existsSync: () => true }));
    vi.doMock("./path-resolver.js", () => ({
      getPathResolver: () => ({
        getRepoPath: async () => "/repo",
        getOrgPath: async () => "/org",
      }),
    }));
    vi.doMock("./settings-service.js", () => ({
      SettingsService: class {
        loadSettings() {
          return null;
        }
        loadMetadata() {
          return null;
        }
      },
    }));
    vi.doMock("./json-io.js", () => ({
      readValidatedJsonFile: () => ({
        data: { template: "org.template" },
      }),
    }));

    const { ConfigResolver } = await import("./config-resolver.js");
    const resolver = new ConfigResolver();

    const result = await resolver.resolve();

    expect(result.effective.template).toBe("org.template");
    expect(result.trace.template).toBe("org");
  });
});
