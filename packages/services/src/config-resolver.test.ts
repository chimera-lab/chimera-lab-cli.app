import { describe, expect, it, vi } from "vitest";
import type { RepoConfig, RepoMetadata } from "@chimera-lab/core";

describe("ConfigResolver", () => {
  it("prioritizes repo template over org template", async () => {
    vi.resetModules();

    vi.doMock("node:fs", () => ({ existsSync: (): boolean => true }));
    vi.doMock("./path-resolver.js", () => ({
      getPathResolver: (): {
        getRepoPath: () => Promise<string>;
        getOrgPath: () => Promise<string>;
      } => ({
        getRepoPath: async (): Promise<string> => "/repo",
        getOrgPath: async (): Promise<string> => "/org",
      }),
    }));
    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return { template: "repo.template" };
        }
        loadMetadata(): RepoMetadata | null {
          return null;
        }
      },
    }));
    vi.doMock("./json-io.js", () => ({
      readValidatedJsonFile: (): { data: { template: string } } => ({
        data: { template: "org.template" },
      }),
    }));

    const { ConfigResolver } = await import("./config-resolver.js");
    const resolver = new ConfigResolver();

    const result = await resolver.resolve();

    expect(result.effective.template).toBe("repo.template");
    expect(result.trace.template).toBe("repo");
  });

  it("uses org template when repo template is not set", async () => {
    vi.resetModules();

    vi.doMock("node:fs", () => ({ existsSync: (): boolean => true }));
    vi.doMock("./path-resolver.js", () => ({
      getPathResolver: (): {
        getRepoPath: () => Promise<string>;
        getOrgPath: () => Promise<string>;
      } => ({
        getRepoPath: async (): Promise<string> => "/repo",
        getOrgPath: async (): Promise<string> => "/org",
      }),
    }));
    vi.doMock("./config-service.js", () => ({
      ConfigService: class {
        loadConfig(): RepoConfig | null {
          return null;
        }
        loadMetadata(): RepoMetadata | null {
          return null;
        }
      },
    }));
    vi.doMock("./json-io.js", () => ({
      readValidatedJsonFile: (): { data: { template: string } } => ({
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
