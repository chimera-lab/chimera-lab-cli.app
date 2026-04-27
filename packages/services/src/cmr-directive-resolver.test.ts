import { describe, expect, it, vi } from "vitest";
import type { CmrDirective } from "@chimera-lab/core";

vi.mock("./org-service.js", () => {
  return {
    getOrgService: () => ({
      getReposByFilter: async ({ suffix }: { suffix: string }) => {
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
      getAllRepos: async () => [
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
      getStats: async () => ({
        totalRepos: 3,
        templateCount: 1,
        bySuffix: { ".project": 1, ".app": 1, ".topic": 1 },
        byLevel: { "1": 1, "2": 1, "3": 1 },
      }),
      getOrgConfig: () => ({ name: "chimera-lab" }),
    }),
  };
});

vi.mock("./settings-service.js", () => {
  const templateParents: Record<string, string | null> = {
    "/org/template.topic/repository.template": null,
    "/org/template.topic/app.template": "repository.template",
    "/org/template.topic/laravel_app.template": "app.template",
  };
  return {
    SettingsService: class {
      private path: string;
      constructor(path: string) { this.path = path; }
      loadMetadata() {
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
      async listSubmodules() {
        return [
          { name: "arts.topic", path: "arts.topic" },
          { name: "chimera-lab-cli.app", path: "original.topic/chimera-lab-cli.app" },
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

  it("resolves project.list to table", async () => {
    const result = await resolver.resolve(makeCmrDirective("project.list"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("| Name |");
    expect(result.content).toContain("chimera-lab-cli");
  });

  it("resolves project.tree to hierarchy", async () => {
    const result = await resolver.resolve(makeCmrDirective("project.tree"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("chimera-lab-cli");
    expect(result.content).toContain("1 repos");
    expect(result.content).toContain("chimera-lab-cli.app");
  });

  it("resolves org.list to table", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.list"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("| Name |");
  });

  it("resolves org.stats to stats", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.stats"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("Total repositories");
    expect(result.content).toContain("3");
  });

  it("returns error for unknown command", async () => {
    const result = await resolver.resolve(makeCmrDirective("unknown.cmd"));
    expect(result.success).toBe(false);
    expect(result.error).toContain("Unknown cmr command");
  });

  it("resolves org.types to suffix table", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.types"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("| Suffix |");
    expect(result.content).toContain("`.topic`");
    expect(result.content).toContain("`.app`");
    expect(result.content).toContain("`.diy`");
    expect(result.content).toContain("Knowledge organization");
  });

  it("resolves org.inheritance to template tree", async () => {
    const result = await resolver.resolve(makeCmrDirective("org.inheritance"));
    expect(result.success).toBe(true);
    expect(result.content).toContain("```text");
    expect(result.content).toContain("repository.template (base)");
    expect(result.content).toContain("app.template");
    expect(result.content).toContain("laravel_app.template");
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
});
