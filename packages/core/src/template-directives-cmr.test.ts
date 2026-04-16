import { describe, expect, it } from "vitest";
import { findCmrDirectives, findPendingCmrDirectives, buildAppliedCmrDirective } from "./template-directives.js";

describe("cmr directives", () => {
  it("parses a simple cmr directive", () => {
    const content = "# Title\n\n<!-- cmr:<project.list> -->\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].type).toBe("cmr");
    expect(result[0].command).toBe("project.list");
    expect(result[0].parsed.group).toBe("project");
    expect(result[0].parsed.subcommand).toBe("list");
    expect(result[0].parsed.params).toEqual({});
    expect(result[0].line).toBe(3);
    expect(result[0].raw).toBe("<!-- cmr:<project.list> -->");
  });

  it("parses a directive with params", () => {
    const content = "# Title\n\n<!-- cmr:<org.list[suffix=app]> -->\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].parsed.group).toBe("org");
    expect(result[0].parsed.subcommand).toBe("list");
    expect(result[0].parsed.params).toEqual({ suffix: "app" });
  });

  it("parses a directive with multiple params", () => {
    const content = "# Title\n\n<!-- cmr:<org.list[suffix=app,pattern=cli]> -->\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].parsed.params).toEqual({ suffix: "app", pattern: "cli" });
  });

  it("finds multiple cmr directives with correct line numbers", () => {
    const content = "# Title\n\n<!-- cmr:<project.list> -->\n\nSome text\n\n<!-- cmr:<org.stats> -->\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(2);
    expect(result[0].command).toBe("project.list");
    expect(result[0].line).toBe(3);
    expect(result[1].command).toBe("org.stats");
    expect(result[1].line).toBe(7);
  });

  it("returns empty array when no cmr directives exist", () => {
    const content = "# Title\n\nJust plain markdown content.\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(0);
  });

  it("returns only cmr directives when mixed with other directive types", () => {
    const content = "# Title\n\n<!-- fragment<./README.md> -->\n\n<!-- cmr:<org.stats> -->\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].type).toBe("cmr");
    expect(result[0].command).toBe("org.stats");
  });

  it("parses applied cmr directive", () => {
    const content = "# Title\n\n<!-- cmr:<project.list;applied> -->\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].command).toBe("project.list");
    expect(result[0].applied).toBe(true);
    expect(result[0].raw).toBe("<!-- cmr:<project.list;applied> -->");
  });

  it("marks non-applied directive as not applied", () => {
    const content = "<!-- cmr:<org.stats> -->\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].applied).toBe(false);
  });

  it("findPendingCmrDirectives excludes applied", () => {
    const content = "<!-- cmr:<project.list;applied> -->\n\n<!-- cmr:<org.stats> -->\n";
    const result = findPendingCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].command).toBe("org.stats");
  });

  it("buildAppliedCmrDirective produces correct tag", () => {
    expect(buildAppliedCmrDirective("project.list")).toBe("<!-- cmr:<project.list;applied> -->");
    expect(buildAppliedCmrDirective("org.list[suffix=app]")).toBe("<!-- cmr:<org.list[suffix=app];applied> -->");
  });

  it("parses applied directive with params", () => {
    const content = "<!-- cmr:<org.list[suffix=app];applied> -->\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].command).toBe("org.list[suffix=app]");
    expect(result[0].applied).toBe(true);
    expect(result[0].parsed.params).toEqual({ suffix: "app" });
  });
});
