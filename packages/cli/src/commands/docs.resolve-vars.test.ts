import { beforeEach, describe, expect, it, vi } from "vitest";

const getOrgPathMock = vi.fn();
const getRepoPathMock = vi.fn();
const getRemoteUrlMock = vi.fn();
const loadMetadataMock = vi.fn();
const loadSettingsMock = vi.fn();
const resolveConfigMock = vi.fn();

vi.mock("@chimera-lab/services", async () => {
  const actual = await vi.importActual<typeof import("@chimera-lab/services")>(
    "@chimera-lab/services"
  );

  class MockSettingsService {
    constructor(_repoPath: string) { }
    loadMetadata() { return loadMetadataMock(); }
    loadSettings() { return loadSettingsMock(); }
  }

  class MockGitClient {
    constructor(_repoPath: string) { }
    async getRemoteUrl() { return getRemoteUrlMock(); }
  }

  return {
    ...actual,
    SettingsService: MockSettingsService,
    GitClient: MockGitClient,
    getPathResolver: () => ({
      getOrgPath: getOrgPathMock,
      getRepoPath: getRepoPathMock,
    }),
    getConfigResolver: () => ({ resolve: resolveConfigMock }),
  };
});

const defaultResolvedConfig = {
  repoPath: "/tmp/chimera-lab.org/some-repo",
  orgPath: "/tmp/chimera-lab.org",
  orgSettings: null,
  repoSettings: null,
  effective: {},
  trace: {
    template: "default" as const,
    validation: "default" as const,
    validationRuleConfig: "default" as const,
    validationDisabledRules: "default" as const,
    llmHeaderPrompts: "default" as const,
    displayColors: "default" as const,
    vars: "default" as const,
  },
};

beforeEach(() => {
  vi.clearAllMocks();
  getOrgPathMock.mockResolvedValue("/tmp/chimera-lab.org");
  getRepoPathMock.mockResolvedValue("/tmp/chimera-lab.org/some-repo");
  getRemoteUrlMock.mockResolvedValue(null);
  loadMetadataMock.mockReturnValue(null);
  loadSettingsMock.mockReturnValue(null);
  resolveConfigMock.mockResolvedValue(defaultResolvedConfig);
});

describe("parseGitHubRemote", () => {
  it("parses an SSH remote", async () => {
    const { parseGitHubRemote } = await import("./docs.js");
    expect(parseGitHubRemote("git@github.com:chimera-lab/widgets.git")).toEqual({
      owner: "chimera-lab",
      repo: "widgets",
    });
  });

  it("parses an HTTPS remote with .git suffix", async () => {
    const { parseGitHubRemote } = await import("./docs.js");
    expect(parseGitHubRemote("https://github.com/chimera-lab/widgets.git")).toEqual({
      owner: "chimera-lab",
      repo: "widgets",
    });
  });

  it("parses an HTTPS remote without .git suffix", async () => {
    const { parseGitHubRemote } = await import("./docs.js");
    expect(parseGitHubRemote("https://github.com/chimera-lab/foo")).toEqual({
      owner: "chimera-lab",
      repo: "foo",
    });
  });

  it("parses a repo name containing a dot (SSH)", async () => {
    const { parseGitHubRemote } = await import("./docs.js");
    expect(
      parseGitHubRemote("git@github.com:chimera-lab/chimera-lab-cli.app.git"),
    ).toEqual({
      owner: "chimera-lab",
      repo: "chimera-lab-cli.app",
    });
  });

  it("parses a repo name containing a dot (HTTPS)", async () => {
    const { parseGitHubRemote } = await import("./docs.js");
    expect(
      parseGitHubRemote("https://github.com/chimera-lab/chimera-lab-cli.app"),
    ).toEqual({
      owner: "chimera-lab",
      repo: "chimera-lab-cli.app",
    });
    expect(
      parseGitHubRemote("https://github.com/chimera-lab/chimera-lab-cli.app.git"),
    ).toEqual({
      owner: "chimera-lab",
      repo: "chimera-lab-cli.app",
    });
  });

  it("returns null for non-GitHub remotes", async () => {
    const { parseGitHubRemote } = await import("./docs.js");
    expect(parseGitHubRemote("git@gitlab.com:owner/repo.git")).toBeNull();
    expect(parseGitHubRemote("not a url")).toBeNull();
  });
});

describe("resolveRenderVariables", () => {
  it("derives repo.owner and repo.url from an SSH remote", async () => {
    getRemoteUrlMock.mockResolvedValue("git@github.com:chimera-lab/widgets.git");

    const { resolveRenderVariables } = await import("./docs.js");
    const vars = await resolveRenderVariables("/tmp/chimera-lab.org/some-repo");

    expect(vars["repo.owner"]).toBe("chimera-lab");
    expect(vars["repo.url"]).toBe("https://github.com/chimera-lab/widgets");
    expect(vars["repo.remote"]).toBe("git@github.com:chimera-lab/widgets.git");
  });

  it("derives repo.owner and repo.url from an HTTPS remote", async () => {
    getRemoteUrlMock.mockResolvedValue("https://github.com/chimera-lab/widgets.git");

    const { resolveRenderVariables } = await import("./docs.js");
    const vars = await resolveRenderVariables("/tmp/chimera-lab.org/some-repo");

    expect(vars["repo.owner"]).toBe("chimera-lab");
    expect(vars["repo.url"]).toBe("https://github.com/chimera-lab/widgets");
  });

  it("joins the first three tags into repo.tagline", async () => {
    loadMetadataMock.mockReturnValue({
      tags: ["alpha", "beta", "gamma", "delta"],
    });

    const { resolveRenderVariables } = await import("./docs.js");
    const vars = await resolveRenderVariables("/tmp/chimera-lab.org/some-repo");

    expect(vars["repo.tagline"]).toBe("alpha · beta · gamma");
  });

  it("reads repo.description from metadata", async () => {
    loadMetadataMock.mockReturnValue({
      description: "  A short description.  ",
    });

    const { resolveRenderVariables } = await import("./docs.js");
    const vars = await resolveRenderVariables("/tmp/chimera-lab.org/some-repo");

    expect(vars["repo.description"]).toBe("A short description.");
  });

  it("omits new keys when source data is missing", async () => {
    loadMetadataMock.mockReturnValue({});
    getRemoteUrlMock.mockResolvedValue(null);

    const { resolveRenderVariables } = await import("./docs.js");
    const vars = await resolveRenderVariables("/tmp/chimera-lab.org/some-repo");

    expect(vars).not.toHaveProperty("repo.description");
    expect(vars).not.toHaveProperty("repo.tagline");
    expect(vars).not.toHaveProperty("repo.owner");
    expect(vars).not.toHaveProperty("repo.url");
    expect(vars).not.toHaveProperty("repo.remote");
  });

  it("derives org.year from createdAt ISO string in metadata", async () => {
    loadMetadataMock.mockReturnValue({ createdAt: "2021-03-15T00:00:00Z" });

    const { resolveRenderVariables } = await import("./docs.js");
    const vars = await resolveRenderVariables("/tmp/chimera-lab.org/some-repo");

    expect(vars["org.year"]).toBe("2021");
  });

  it("sets repo.type from metadata", async () => {
    loadMetadataMock.mockReturnValue({ repo: { type: "app" } });

    const { resolveRenderVariables } = await import("./docs.js");
    const vars = await resolveRenderVariables("/tmp/chimera-lab.org/some-repo");

    expect(vars["repo.type"]).toBe("app");
  });

  it("sets org.slogan from repo settings config", async () => {
    resolveConfigMock.mockResolvedValue({
      ...defaultResolvedConfig,
      repoSettings: { org: { slogan: "Build the future" } },
    });

    const { resolveRenderVariables } = await import("./docs.js");
    const vars = await resolveRenderVariables("/tmp/chimera-lab.org/some-repo");

    expect(vars["org.slogan"]).toBe("Build the future");
  });
});
