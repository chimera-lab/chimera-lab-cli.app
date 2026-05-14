import { describe, expect, it } from "vitest";
import { buildTopicTree, renderTopicTree } from "./topic-tree.js";
import type { RepoModel } from "@chimera-lab/core";

function makeRepo(overrides: Partial<RepoModel> & { name: string; path: string }): RepoModel {
  return {
    level: 0,
    isPlanned: false,
    isTemplate: false,
    defaultBranch: "main",
    ...overrides,
  };
}

describe("buildTopicTree", () => {
  it("returns empty array when no topic repos exist", () => {
    const repos = [makeRepo({ name: "foo.app", path: "/org/foo.app", suffix: ".app" })];
    expect(buildTopicTree(repos)).toHaveLength(0);
  });

  it("builds root nodes from top-level topics", () => {
    const repos = [
      makeRepo({ name: "arts.topic", path: "/org/arts.topic", suffix: ".topic", level: 1 }),
      makeRepo({
        name: "humanities.topic",
        path: "/org/humanities.topic",
        suffix: ".topic",
        level: 1,
      }),
    ];
    const tree = buildTopicTree(repos);
    expect(tree).toHaveLength(2);
    expect(tree.map((n) => n.name)).toEqual(["arts", "humanities"]);
  });

  it("wires child topics under their parent", () => {
    const repos = [
      makeRepo({ name: "arts.topic", path: "/org/arts.topic", suffix: ".topic", level: 1 }),
      makeRepo({
        name: "art.topic",
        path: "/org/arts.topic/art.topic",
        suffix: ".topic",
        level: 2,
      }),
    ];
    const tree = buildTopicTree(repos);
    expect(tree).toHaveLength(1);
    expect(tree[0]!.children).toHaveLength(1);
    expect(tree[0]!.children[0]!.name).toBe("art");
  });

  it("assigns leaf repos to their direct parent topic", () => {
    const repos = [
      makeRepo({ name: "arts.topic", path: "/org/arts.topic", suffix: ".topic", level: 1 }),
      makeRepo({
        name: "gallery.app",
        path: "/org/arts.topic/gallery.app",
        suffix: ".app",
        level: 2,
      }),
    ];
    const tree = buildTopicTree(repos);
    expect(tree[0]!.leafRepos).toHaveLength(1);
    expect(tree[0]!.leafRepos[0]!.name).toBe("gallery.app");
  });

  it("does not assign templates as leaf repos", () => {
    const repos = [
      makeRepo({ name: "arts.topic", path: "/org/arts.topic", suffix: ".topic", level: 1 }),
      makeRepo({
        name: "app.template",
        path: "/org/arts.topic/app.template",
        suffix: ".app",
        level: 2,
        isTemplate: true,
      }),
    ];
    const tree = buildTopicTree(repos);
    expect(tree[0]!.leafRepos).toHaveLength(0);
  });
});

describe("renderTopicTree", () => {
  it("renders a simple tree", () => {
    const nodes = [
      {
        name: "arts",
        path: "/org/arts.topic",
        level: 1,
        children: [],
        leafRepos: [],
      },
    ];
    const lines = renderTopicTree(nodes);
    expect(lines).toHaveLength(1);
    expect(lines[0]).toBe("**arts**");
  });

  it("renders leaf repos under a topic", () => {
    const nodes = [
      {
        name: "arts",
        path: "/org/arts.topic",
        level: 1,
        children: [],
        leafRepos: [
          makeRepo({ name: "gallery.app", path: "/org/arts.topic/gallery.app", suffix: ".app" }),
        ],
      },
    ];
    const lines = renderTopicTree(nodes);
    expect(lines.some((l) => l.includes("gallery"))).toBe(true);
  });
});
