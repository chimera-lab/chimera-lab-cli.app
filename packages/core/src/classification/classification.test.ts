import { describe, expect, it } from "vitest";
import {
  BUILTIN_CLASSIFICATION_SCHEMES,
  BUILTIN_SCHEME_IDS,
  CHIMERA_LAB_SCHEME,
  ClassificationSchemeSchema,
  ConfigSchema,
  OrgConfigSchema,
  RepoConfigSchema,
  detectNodeCollisions,
  evaluateTopicFolder,
  formatTopicFolderName,
  getBuiltinScheme,
  parseTopicFolderName,
  resolveClassificationCascade,
  resolvePivotTransition,
  resolveTopicToken,
} from "../index.js";

describe("Classification schemas and built-ins", () => {
  it("validates all built-in schemes with the same ClassificationSchemeSchema", () => {
    expect(BUILTIN_SCHEME_IDS).toEqual(["chimera-lab", "cdd", "lcc", "cdu"]);
    for (const id of BUILTIN_SCHEME_IDS) {
      const parsed = ClassificationSchemeSchema.parse(BUILTIN_CLASSIFICATION_SCHEMES[id]);
      expect(parsed.id).toBe(id);
    }
  });

  it("defines canonical chimera-lab with 7 top-level themes, no digital-infrastructure, optional 7.1-7.5, facets, and support 0", () => {
    const topLevelThemes = CHIMERA_LAB_SCHEME.nodes.filter((n) => !n.parent && !n.isSupport);
    expect(topLevelThemes).toHaveLength(7);
    expect(CHIMERA_LAB_SCHEME.nodes.some((n) => n.id.includes("digital-infrastructure"))).toBe(
      false
    );
    expect(CHIMERA_LAB_SCHEME.requireCode).toBe(false);

    const support = CHIMERA_LAB_SCHEME.nodes.find((n) => n.code === "0");
    expect(support?.isSupport).toBe(true);

    const knowledgeSubs = CHIMERA_LAB_SCHEME.nodes.filter((n) => n.parent === "knowledge");
    expect(knowledgeSubs.map((n) => n.code)).toEqual(["7.1", "7.2", "7.3", "7.4", "7.5"]);
    expect(knowledgeSubs.every((n) => n.optional === true)).toBe(true);
    expect(CHIMERA_LAB_SCHEME.facets?.length).toBeGreaterThan(0);
  });

  it("never aliases scheme IDs", () => {
    expect(getBuiltinScheme("chimera-lab")?.id).toBe("chimera-lab");
    expect(getBuiltinScheme("dewey")).toBeUndefined();
    expect(getBuiltinScheme("udc")).toBeUndefined();
    expect(getBuiltinScheme("chimera")).toBeUndefined();
  });

  it("integrates classification into ConfigSchema/OrgConfigSchema/RepoConfigSchema and preserves unknown keys", () => {
    const input = {
      template: "org.template",
      unknownFutureKey: "keep-me",
      classification: {
        scheme: "cdd",
        requireCode: true,
        extraClassificationKey: 42,
      },
    };
    expect(ConfigSchema.parse(input)).toMatchObject(input);
    expect(OrgConfigSchema.parse(input)).toMatchObject(input);
    expect(RepoConfigSchema.parse(input)).toMatchObject(input);
  });
});

describe("Topic folder parsing and formatting", () => {
  it("parses {code}_{slug}.topic and {slug}.topic", () => {
    expect(parseTopicFolderName("7.1_knowledge-foundations.topic")).toEqual({
      raw: "7.1_knowledge-foundations.topic",
      isTopic: true,
      code: "7.1",
      slug: "knowledge-foundations",
    });
    expect(parseTopicFolderName("knowledge.topic")).toEqual({
      raw: "knowledge.topic",
      isTopic: true,
      slug: "knowledge",
    });
    expect(parseTopicFolderName("README.md")).toEqual({
      raw: "README.md",
      isTopic: false,
      slug: "README.md",
    });
  });

  it("formats topic folder names", () => {
    expect(formatTopicFolderName("support", "0")).toBe("0_support.topic");
    expect(formatTopicFolderName("knowledge")).toBe("knowledge.topic");
  });
});

describe("Cascade resolution, aliases, and collisions", () => {
  it("resolves nearest-level-wins field-by-field without named patterns", () => {
    const { effective, trace } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          requireCode: true,
          facets: ["domain", "audience"],
          aliases: { math: "500" },
        },
      },
      {
        source: "repo",
        config: {
          scheme: "lcc",
          aliases: { sci: "Q" },
        },
      },
    ]);

    expect(effective.schemeId).toBe("lcc");
    expect(effective.requireCode).toBe(true);
    expect(effective.facets).toEqual(["domain", "audience"]);
    expect(effective.aliases).toEqual({ math: "500", sci: "Q" });
    expect(trace.scheme).toBe("repo");
    expect(trace.requireCode).toBe("org");
    expect(trace.facets).toBe("org");
  });

  it("detects alias and code collisions deterministically", () => {
    const collisions = detectNodeCollisions([
      { id: "a", label: "A", code: "1", aliases: ["shared"] },
      { id: "b", label: "B", code: "1", aliases: ["shared"] },
    ]);
    expect(collisions).toEqual([
      { kind: "code", key: "1", nodeIds: ["a", "b"] },
      { kind: "alias", key: "shared", nodeIds: ["a", "b"] },
    ]);

    const res = resolveTopicToken("shared", [
      { id: "a", label: "A", aliases: ["shared"] },
      { id: "b", label: "B", aliases: ["shared"] },
    ]);
    expect(res).toEqual({
      status: "ambiguous",
      key: "shared",
      candidates: ["a", "b"],
      matchedBy: "alias",
    });
  });

  it("converts between schemes strictly through chimera-lab pivot and reports unmapped/lossy transitions", () => {
    const exact = resolvePivotTransition("500", "cdd", "lcc");
    expect(exact.canonicalNodeIds).toEqual(["science-mathematics"]);
    expect(exact.targetNodeIds).toEqual(["G", "Q", "R"]);
    expect(exact.status).toBe("lossy");
    expect(exact.issues.some((i) => i.code === "lossy_pivot")).toBe(true);

    const unmapped = resolvePivotTransition("999", "cdd", "lcc");
    expect(unmapped.status).toBe("unmapped");
    expect(unmapped.issues.some((i) => i.code === "unmapped_source")).toBe(true);
  });

  it("returns identity [sourceNode.id] when source and target schemes are identical", () => {
    const res = resolvePivotTransition("100", "cdd", "cdd");
    expect(res.targetNodeIds).toEqual(["100"]);
    expect(res.status).toBe("exact");
  });

  it("marks N:1 mappings into chimera-lab as lossy", () => {
    const res = resolvePivotTransition("800", "cdd", "chimera-lab");
    expect(res.canonicalNodeIds).toEqual(["culture-arts"]);
    expect(res.targetNodeIds).toEqual(["culture-arts"]);
    expect(res.status).toBe("lossy");
    expect(res.issues.some((i) => i.code === "lossy_pivot")).toBe(true);
  });

  it("guards scheme lookup against prototype keys", () => {
    const { effective } = resolveClassificationCascade([
      { source: "org", config: { scheme: "constructor" } },
    ]);
    expect(effective.activeScheme).toBeNull();
    expect(effective.issues.some((i) => i.code === "unknown_scheme")).toBe(true);

    const pivot = resolvePivotTransition("100", "constructor", "chimera-lab");
    expect(pivot.status).toBe("unmapped");
    expect(pivot.issues.some((i) => i.code === "unknown_scheme")).toBe(true);
  });

  it("reports invalid codePattern as an error issue instead of throwing", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "custom-bad-regex",
          schemes: {
            "custom-bad-regex": {
              id: "custom-bad-regex",
              label: "Bad Regex Scheme",
              requireCode: true,
              codePattern: "[unclosed",
              nodes: [{ id: "n1", code: "1", label: "One" }],
            },
          },
        },
      },
    ]);
    expect(effective.issues.some((i) => i.code === "invalid_code_pattern")).toBe(true);

    const evaluated = evaluateTopicFolder(
      { folderName: "1_one.topic", gitInitialized: true, isTTY: false },
      effective
    );
    expect(evaluated.status).toBe("invalid");
    expect(evaluated.issues.some((i) => i.code === "invalid_code_pattern")).toBe(true);
  });

  it("rejects aliases and custom mappings pointing to unknown nodes", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "chimera-lab",
          aliases: { ghost: "does-not-exist" },
        },
      },
    ]);
    expect(
      effective.issues.some(
        (i) => i.code === "unknown_topic" && i.severity === "error" && i.nodeId === "does-not-exist"
      )
    ).toBe(true);

    const badMapping = resolvePivotTransition("500", "cdd", "lcc", undefined, {
      "500": "nonexistent-canonical",
    });
    expect(badMapping.status).toBe("unmapped");
    expect(badMapping.issues.some((i) => i.code === "unmapped_target")).toBe(true);
  });

  it("warns instead of erroring when an inherited alias targets a node valid in another known scheme", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          aliases: { math: "500" },
        },
      },
      {
        source: "repo",
        config: {
          scheme: "lcc",
        },
      },
    ]);

    const aliasIssue = effective.issues.find(
      (i) => i.code === "unknown_topic" && i.nodeId === "500"
    );
    expect(aliasIssue).toBeDefined();
    expect(aliasIssue?.severity).toBe("warning");
    expect(effective.issues.some((i) => i.severity === "error")).toBe(false);
  });

  it("errors when config mappings point to a destination unknown in all known schemes", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: { "600": "nope" },
        },
      },
    ]);

    expect(
      effective.issues.some(
        (i) => i.code === "unmapped_target" && i.severity === "error" && i.nodeId === "nope"
      )
    ).toBe(true);
  });
});

describe("Topic evaluation (TTY vs non-TTY, support node 0, .git)", () => {
  it("treats missing required code as unverified without prompt in non-TTY and prompts in TTY", () => {
    const { effective } = resolveClassificationCascade([
      { source: "org", config: { scheme: "cdd" } },
    ]);

    const nonTty = evaluateTopicFolder(
      { folderName: "science.topic", gitInitialized: true, isTTY: false },
      effective
    );
    expect(nonTty.status).toBe("unverified");
    expect(nonTty.needsCodePrompt).toBe(false);

    const tty = evaluateTopicFolder(
      { folderName: "science.topic", gitInitialized: true, isTTY: true },
      effective
    );
    expect(tty.status).toBe("unverified");
    expect(tty.needsCodePrompt).toBe(true);
  });

  it("keeps support node code 0 non-failing and allows optional codes in chimera-lab", () => {
    const { effective } = resolveClassificationCascade([
      { source: "org", config: { scheme: "chimera-lab" } },
    ]);

    const support = evaluateTopicFolder(
      { folderName: "0_support.topic", gitInitialized: true, isTTY: false },
      effective
    );
    expect(support.isSupport).toBe(true);
    expect(support.status).toBe("valid");

    const noCode = evaluateTopicFolder(
      { folderName: "knowledge.topic", gitInitialized: true, isTTY: false },
      effective
    );
    expect(noCode.status).toBe("valid");
  });

  it("marks missing .git as unverified in non-TTY and promptable in TTY", () => {
    const { effective } = resolveClassificationCascade([
      { source: "org", config: { scheme: "chimera-lab" } },
    ]);

    const nonTty = evaluateTopicFolder(
      { folderName: "knowledge.topic", gitInitialized: false, isTTY: false },
      effective
    );
    expect(nonTty.status).toBe("unverified");
    expect(nonTty.needsGitPrompt).toBe(false);

    const tty = evaluateTopicFolder(
      { folderName: "knowledge.topic", gitInitialized: false, isTTY: true },
      effective
    );
    expect(tty.status).toBe("unverified");
    expect(tty.needsGitPrompt).toBe(true);
  });
});
