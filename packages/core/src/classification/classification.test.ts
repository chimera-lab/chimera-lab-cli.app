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
      toCanonical: { cdd: { "500": "nonexistent-canonical" } },
      fromCanonical: {},
    });
    expect(badMapping.status).toBe("unmapped");
    expect(badMapping.issues.some((i) => i.code === "unmapped_target")).toBe(true);
  });

  it("applies toCanonical only to the source step and fromCanonical only to the destination step", () => {
    const sourceOverride = resolvePivotTransition("500", "cdd", "chimera-lab", undefined, {
      toCanonical: { cdd: { "500": "culture-arts" } },
      fromCanonical: {},
    });
    expect(sourceOverride.canonicalNodeIds).toEqual(["culture-arts"]);
    expect(sourceOverride.targetNodeIds).toEqual(["culture-arts"]);

    // A fromCanonical entry keyed by the canonical ID must not change the source step
    const destOnly = resolvePivotTransition("500", "cdd", "lcc", undefined, {
      toCanonical: {},
      fromCanonical: { lcc: { "science-mathematics": ["G"] } },
    });
    expect(destOnly.canonicalNodeIds).toEqual(["science-mathematics"]);
    expect(destOnly.targetNodeIds).toEqual(["G"]);
  });

  it("validates fromCanonical destination values against the destination scheme", () => {
    const res = resolvePivotTransition("500", "cdd", "lcc", undefined, {
      toCanonical: {},
      fromCanonical: { lcc: { "science-mathematics": ["not-in-lcc"] } },
    });
    expect(res.status).toBe("unmapped");
    expect(res.issues.some((i) => i.code === "unmapped_target")).toBe(true);
  });

  it("uses a fromCanonical block only for its owning destination scheme", () => {
    const toDdc = resolvePivotTransition("500", "cdd", "ddc", undefined, {
      toCanonical: {},
      fromCanonical: { lcc: { "science-mathematics": ["G"] } },
    });
    expect(toDdc.targetNodeIds).not.toContain("G");
  });

  it("reports a target-side N:1 mapping as lossy even with a single representative folder", () => {
    const res = resolvePivotTransition("500", "cdd", "lcc", undefined, {
      toCanonical: {},
      fromCanonical: {
        lcc: { "science-mathematics": ["G"], "culture-arts": ["G"] },
      },
    });
    expect(res.canonicalNodeIds).toEqual(["science-mathematics"]);
    expect(res.targetNodeIds).toEqual(["G"]);
    expect(res.status).toBe("lossy");
    expect(res.issues.some((i) => i.code === "lossy_pivot")).toBe(true);
  });

  it("rejects the legacy flat mappings shape instead of shimming it", () => {
    const legacy = ConfigSchema.safeParse({
      classification: { scheme: "cdd", mappings: { "500": "science-mathematics" } },
    });
    expect(legacy.success).toBe(false);

    const directional = ConfigSchema.safeParse({
      classification: {
        scheme: "cdd",
        mappings: { toCanonical: { cdd: { "500": "science-mathematics" } } },
      },
    });
    expect(directional.success).toBe(true);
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

  it("validates directional mappings contextually and merges each direction nearest-wins", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: { fromCanonical: { lcc: { "science-mathematics": ["G"] } } },
        },
      },
      {
        source: "repo",
        config: {
          mappings: { toCanonical: { cdd: { "500": "science-mathematics" } } },
        },
      },
    ]);
    expect(effective.mappings.fromCanonical).toEqual({ lcc: { "science-mathematics": ["G"] } });
    expect(effective.mappings.toCanonical).toEqual({ cdd: { "500": "science-mathematics" } });
    expect(effective.issues.filter((i) => i.severity === "error")).toEqual([]);
  });

  it("errors on unknown source or destination scheme keys in either direction", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: {
            toCanonical: { cddd: { "500": "science-mathematics" } },
            fromCanonical: { lccc: { "science-mathematics": ["G"] } },
          },
        },
      },
    ]);
    const unknown = effective.issues.filter((i) => i.code === "unknown_scheme");
    expect(unknown.map((i) => i.message).join("\n")).toMatch(/cddd/);
    expect(unknown.map((i) => i.message).join("\n")).toMatch(/lccc/);
    expect(unknown.every((i) => i.severity === "error")).toBe(true);
  });

  it("validates every configured fromCanonical value, even when no folder uses it", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: { fromCanonical: { lcc: { "science-mathematics": ["NOPE"] } } },
        },
      },
    ]);
    expect(
      effective.issues.some(
        (i) => i.code === "unmapped_target" && i.severity === "error" && i.nodeId === "NOPE"
      )
    ).toBe(true);
  });

  it("keeps an inherited cdd toCanonical block valid after the child switches to lcc", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: { toCanonical: { cdd: { "500": "science-mathematics" } } },
        },
      },
      { source: "repo", config: { scheme: "lcc" } },
    ]);
    expect(effective.issues.filter((i) => i.severity === "error")).toEqual([]);
    expect(effective.mappings.toCanonical).toEqual({ cdd: { "500": "science-mathematics" } });
  });

  it("still errors on an inherited cdd toCanonical block with an invalid cdd key after switching to lcc", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: { toCanonical: { cdd: { "not-in-cdd": "science-mathematics" } } },
        },
      },
      { source: "repo", config: { scheme: "lcc" } },
    ]);
    expect(
      effective.issues.some(
        (i) => i.code === "unmapped_source" && i.severity === "error" && i.nodeId === "not-in-cdd"
      )
    ).toBe(true);
  });

  it("reports a configured N:1 fromCanonical mapping as a deterministic lossy warning", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: {
            fromCanonical: { cdd: { "science-mathematics": ["500"], "culture-arts": ["500"] } },
          },
        },
      },
    ]);
    const lossy = effective.issues.filter((i) => i.code === "lossy_pivot");
    expect(lossy).toHaveLength(1);
    expect(lossy[0]?.severity).toBe("warning");
    expect(lossy[0]?.candidates).toEqual(["culture-arts", "science-mathematics"]);
    expect(effective.issues.filter((i) => i.severity === "error")).toEqual([]);
  });

  it("errors when toCanonical keys are not active-scheme nodes or values are not chimera-lab nodes", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: {
            toCanonical: {
              cdd: { "not-in-cdd": "science-mathematics", "500": "not-canonical" },
            },
          },
        },
      },
    ]);
    expect(
      effective.issues.some(
        (i) => i.code === "unmapped_source" && i.severity === "error" && i.nodeId === "not-in-cdd"
      )
    ).toBe(true);
    expect(
      effective.issues.some(
        (i) =>
          i.code === "unmapped_target" && i.severity === "error" && i.nodeId === "not-canonical"
      )
    ).toBe(true);
  });

  it("errors when fromCanonical keys are not chimera-lab nodes", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: { fromCanonical: { lcc: { "500": ["G"] } } },
        },
      },
    ]);
    expect(
      effective.issues.some(
        (i) => i.code === "unmapped_source" && i.severity === "error" && i.nodeId === "500"
      )
    ).toBe(true);
  });

  it("errors when config mappings point to a canonical node unknown to chimera-lab", () => {
    const { effective } = resolveClassificationCascade([
      {
        source: "org",
        config: {
          scheme: "cdd",
          mappings: { toCanonical: { cdd: { "600": "nope" } } },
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
