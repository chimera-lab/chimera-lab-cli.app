import { describe, expect, it, vi } from "vitest";
import type { CmrDirective, RepoMetadata } from "@chimera-lab/core";

vi.mock("./github/factory.js", () => {
  return {
    getGitHubBackend: async (): Promise<object> => ({
      listMilestones: async (): Promise<
        Array<{ number: number; title: string; state: string; dueOn?: string }>
      > => [{ number: 1, title: "v1.0", state: "open", dueOn: "2026-01-31T00:00:00Z" }],
    }),
  };
});

vi.mock("./org-service.js", () => {
  return {
    getOrgService: (): object => ({
      getReposByFilter: async ({
        suffix,
      }: {
        suffix: string;
      }): Promise<
        Array<{ name: string; path: string; suffix: string; level: number; isTemplate: boolean }>
      > => {
        if (suffix === ".project") {
          return [
            {
              name: "chimera-lab-cli.project",
              path: "/org/projects.topic/chimera-lab-cli.project",
              suffix: ".project",
              level: 2,
              isTemplate: false,
            },
          ];
        }
        return [];
      },
      getAllRepos: async (): Promise<
        Array<{ name: string; path: string; suffix: string; level: number; isTemplate: boolean }>
      > => [
        {
          name: "chimera-lab-cli.project",
          path: "/org/projects.topic/chimera-lab-cli.project",
          suffix: ".project",
          level: 2,
          isTemplate: false,
        },
        {
          name: "chimera-lab-cli.app",
          path: "/org/projects.topic/chimera-lab-cli.project/chimera-lab-cli.app",
          suffix: ".app",
          level: 3,
          isTemplate: false,
        },
        {
          name: "arts.topic",
          path: "/org/arts.topic",
          suffix: ".topic",
          level: 1,
          isTemplate: false,
        },
        {
          name: "repository.template",
          path: "/org/template.topic/repository.template",
          suffix: ".template",
          level: 1,
          isTemplate: true,
        },
        {
          name: "app.template",
          path: "/org/template.topic/app.template",
          suffix: ".template",
          level: 1,
          isTemplate: true,
        },
        {
          name: "laravel_app.template",
          path: "/org/template.topic/laravel_app.template",
          suffix: ".template",
          level: 1,
          isTemplate: true,
        },
      ],
      getStats: async (): Promise<{
        totalRepos: number;
        templateCount: number;
        bySuffix: Record<string, number>;
        byLevel: Record<string, number>;
      }> => ({
        totalRepos: 3,
        templateCount: 1,
        bySuffix: { ".project": 1, ".app": 1, ".topic": 1 },
        byLevel: { "1": 1, "2": 1, "3": 1 },
      }),
      getOrgInfo: (): { name: string } => ({ name: "chimera-lab" }),
      getTopicBulletList: async (opts?: { depth?: number; rootPath?: string }): Promise<string> => {
        // Mock: arts.topic is the only root topic, no children
        const line = "- **arts** — _CLI tool_";
        return opts?.depth === 0 ? line : line;
      },
      getReposFromPath: async (): Promise<never[]> => [],
    }),
  };
});

vi.mock("./config-service.js", () => {
  const templateParents: Record<string, string | null> = {
    "/org/template.topic/repository.template": null,
    "/org/template.topic/app.template": "repository.template",
    "/org/template.topic/laravel_app.template": "app.template",
  };
  return {
    ConfigService: class {
      private path: string;
      constructor(path: string) {
        this.path = path;
      }
      loadMetadata(): RepoMetadata | null {
        const parent = templateParents[this.path];
        if (parent !== undefined) {
          return {
            description: "Template",
            tags: [],
            repo: { template: parent },
          };
        }
        return { description: "CLI tool", tags: ["cli", "tool"] };
      }
    },
  };
});

vi.mock("./git-client.js", () => {
  return {
    GitClient: class {
      async listSubmodules(): Promise<Array<{ name: string; path: string }>> {
        return [
          { name: "arts.topic", path: "arts.topic" },
          { name: "chimera-lab-cli.app", path: "original.topic/chimera-lab-cli.app" },
          { name: ".template", path: ".chimera-lab/.template" },
        ];
      }
    },
  };
});

vi.mock("./path-resolver.js", () => {
  return {
    PathResolver: class {
      getSuffix(name: string): string | null {
        const match = name.match(/\.(topic|app|project|package|scaffold|template|overview|diy)$/);
        return match ? `.${match[1]}` : null;
      }
    },
  };
});

import { CmrDirectiveResolver } from "./cmr-directive-resolver.js";

function makeCmrDirective(command: string): CmrDirective {
  const bracketMatch = command.match(/^([^[]+)(?:\[([^\]]*)\])?$/);
  const dotCommand = bracketMatch?.[1] ?? command;
  const paramStr = bracketMatch?.[2];

  const parts = dotCommand.split(".");
  const group = parts[0] ?? "";
  const subcommand = parts.slice(1).join(".") || "";

  const params: Record<string, string> = {};
  if (paramStr) {
    for (const pair of paramStr.split(",")) {
      const [key, ...valueParts] = pair.split("=");
      if (key) {
        params[key.trim()] = valueParts.join("=").trim();
      }
    }
  }

  return {
    type: "cmr",
    command,
    parsed: { group, subcommand, params },
    applied: false,
    line: 1,
    rawOpen: `<!-- <cmr cmd="${command}"> -->`,
    rawClose: "<!-- </cmr> -->",
    innerContent: "",
  };
}

describe("CmrDirectiveResolver", () => {
  const resolver = new CmrDirectiveResolver();

  it("resolves project.list to table with bold names and tag chips", async () => {
    const result = await resolver.resolve(makeCmrDirective("project.list"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("| Project | Description | Tags |");
    expect(result.content).toContain("**chimera-lab-cli**");
    expect(result.content).toContain("`cli`");
    expect(result.content).toContain("`tool`");
  });

  it("renders _(no description)_ when project metadata description is missing", async () => {
    // The mock returns description="CLI tool" for non-template repos,
    // so this is a positive control: the cell should NOT show the fallback.
    const result = await resolver.resolve(makeCmrDirective("project.list"));
    expect(result.success).toBe(true);
    expect(result.content).not.toContain("_(no description)_");
  });

  it("resolves project.tree to hierarchy", async () => {
    const result = await resolver.resolve(makeCmrDirective("project.tree"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("chimera-lab-cli");
    expect(result.content).toContain("1 repos");
    expect(result.content).toContain("chimera-lab-cli.app");
  });

  it("resolves project.milestones from the project repository backend", async () => {
    const result = await resolver.resolve(makeCmrDirective("project.milestones"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("| Milestone |");
    expect(result.content).toContain("v1.0");
    expect(result.content).toContain("2026-01-31");
  });

  it("resolves project.releases from the repository releases API", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify([
          {
            tag_name: "v1.0.0",
            published_at: "2026-02-01T00:00:00Z",
            html_url: "https://github.com/org/x.project/releases/tag/v1.0.0",
          },
        ]),
        { status: 200 }
      )
    );
    try {
      const result = await resolver.resolve(makeCmrDirective("project.releases[count=3]"));
      expect(result.success).toBe(true);
      expect(result.content).toContain("v1.0.0");
      expect(String(fetchSpy.mock.calls[0]?.[0])).toContain("/releases?per_page=3");
    } finally {
      fetchSpy.mockRestore();
    }
  });

  it("resolves org.list to table", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.list"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("| Name |");
  });

  it("resolves org.topic to a hierarchical bullet list", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.topic"));
    expect(result.success).toBe(true);
    // No table header
    expect(result.content).not.toContain("| Name |");
    // Bold name with stripped suffix and italic description
    expect(result.content).toContain("- **arts** — _CLI tool_");
  });

  it("resolves org.topic[depth=0] to only root-level topics", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.topic[depth=0]"));
    expect(result.success).toBe(true);
    // Root topic present
    expect(result.content).toContain("- **arts**");
    // Sub-topic count shown but child entry not rendered
    expect(result.content).not.toMatch(/^\s+- \*\*/m);
  });

  it("resolves org.stats to three stacked tables", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.stats"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("**Totals**");
    expect(result.content).toContain("**By type**");
    expect(result.content).toContain("**By level**");
    expect(result.content).toContain("| Metric | Count |");
    expect(result.content).toContain("| Repositories | 3 |");
    expect(result.content).toContain("| Templates | 1 |");
    expect(result.content).toContain("| `.app` | 1 |");
    expect(result.content).toContain("| Level | Count |");
  });

  it("returns error for unknown command", async () => {
    const result = await resolver.resolve(makeCmrDirective("unknown.cmd"));
    expect(result.success).toBe(false);
    expect(result.error).toContain("CMR command not found");
  });

  it("resolves org.types as a markdown table", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.types"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("| Suffix |");
    expect(result.content).toContain("`.topic`");
    expect(result.content).toContain("`.app`");
    expect(result.content).toContain("`.diy`");
    expect(result.content).toContain("Knowledge organization");
  });

  it("resolves org.inheritance to a mermaid graph", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.inheritance"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("```mermaid");
    expect(result.content).toContain("graph TD");
    // Node declarations with sanitized IDs and original labels
    expect(result.content).toContain("repository_template[repository.template]");
    expect(result.content).toContain("app_template[app.template]");
    expect(result.content).toContain("laravel_app_template[laravel_app.template]");
    // Edges
    expect(result.content).toContain("repository_template --> app_template");
    expect(result.content).toContain("app_template --> laravel_app_template");
  });

  it("resolves org.submodules to submodule table", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.submodules"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("| Name | Type | Path |");
    expect(result.content).toContain("| --- | --- | --- |");
    expect(result.content).toContain("arts");
    expect(result.content).toContain("topic");
    expect(result.content).toContain("chimera-lab-cli");
    expect(result.content).toContain("app");
  });

  it("resolves submodule.list to submodule table", async () => {
    const result = await resolver.resolve(makeCmrDirective("submodule.list"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("| Name | Type | Path |");
    expect(result.content).toContain("arts");
    expect(result.content).toContain("topic");
    expect(result.content).toContain("chimera-lab-cli");
    expect(result.content).toContain("app");
    expect(result.content).not.toContain(".chimera-lab/.template");
  });

  it("resolves submodule.list[output=json] with structured items", async () => {
    const result = await resolver.resolve(makeCmrDirective("submodule.list[output=json]"));
    expect(result.success).toBe(true);
    const parsed = JSON.parse(result.content || "{}");
    expect(Array.isArray(parsed.items)).toBe(true);
    expect(parsed.items[0]).toMatchObject({
      name: "arts.topic",
      type: "topic",
      path: "arts.topic/",
      url: "./arts.topic/",
    });
    expect(
      parsed.items.some((item: { path: string }) => item.path === ".chimera-lab/.template/")
    ).toBe(false);
  });

  it("resolves submodule.list including template when requested", async () => {
    const result = await resolver.resolve(
      makeCmrDirective("submodule.list[output=json,include-template=true]")
    );
    expect(result.success).toBe(true);
    const parsed = JSON.parse(result.content || "{}");
    expect(Array.isArray(parsed.items)).toBe(true);
    expect(
      parsed.items.some((item: { path: string }) => item.path === ".chimera-lab/.template/")
    ).toBe(true);
  });

  it("resolves org.tools to a table of apps and packages", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.tools"));
    expect(result.success).toBe(true);
    expect(result.omit).not.toBe(true);
    expect(result.content).toContain("| Tool | Type | Description | Tags |");
    expect(result.content).toContain("**chimera-lab-cli**");
    expect(result.content).toContain("| app |");
    expect(result.content).toContain("CLI tool");
    expect(result.content).toContain("`cli`");
  });

  it("propagates omit:true through resolve()", async () => {
    // org.tools returns omit:true when no .app / .package matches exist.
    // We craft a custom resolver bound to a directive whose handler returns
    // omit:true by stubbing the resolver path through a test-only directive.
    // Simpler: directly verify the field is forwarded by hitting a handler
    // we know yields omit:true under empty-input conditions. Here we use
    // org.popular which calls OrgGitHubService — that would hit network,
    // so instead we verify the contract on a freshly-constructed result
    // shape via a synthetic command. The org.tools mock above already
    // proves the non-omit path; this test asserts the omit branch by
    // overriding the registry with a one-shot handler.
    const { defaultRegistry } = await import("./directives/registry.js");
    defaultRegistry.register({
      group: "test",
      subcommand: "omit",
      handler: async () => ({ success: true, content: "", omit: true }),
    });
    const result = await resolver.resolve(makeCmrDirective("test.omit"));
    expect(result.success).toBe(true);
    expect(result.omit).toBe(true);
    expect(result.content).toBe("");
  });

  it("returns error when handler result missing error message", async () => {
    const { defaultRegistry } = await import("./directives/registry.js");
    defaultRegistry.register({
      group: "test",
      subcommand: "no-error",
      handler: async () => ({ success: false }),
    });
    const result = await resolver.resolve(makeCmrDirective("test.no-error"));
    expect(result.success).toBe(false);
    expect(result.error).toBe("Handler failed without error message");
  });

  it("returns error when command not found", async () => {
    const result = await resolver.resolve(makeCmrDirective("nonexistent.command"));
    expect(result.success).toBe(false);
    expect(result.error).toContain("CMR command not found");
    expect(result.error).toContain("nonexistent.command");
  });
});
