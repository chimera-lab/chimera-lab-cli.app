import { describe, expect, it } from "vitest";
import {
  findCmrDirectives,
  findPendingCmrDirectives,
  buildPendingCmrDirective,
} from "./template-directives.js";

describe("cmr directives", () => {
  it("parses a simple cmr directive", () => {
    const content = '# Title\n\n<!-- <cmr cmd="project.list"> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.type).toBe("cmr");
    expect(result[0]!.command).toBe("project.list");
    expect(result[0]!.parsed.group).toBe("project");
    expect(result[0]!.parsed.subcommand).toBe("list");
    expect(result[0]!.parsed.params).toEqual({});
    expect(result[0]!.line).toBe(3);
    expect(result[0]!.rawOpen).toBe('<!-- <cmr cmd="project.list"> -->');
  });

  it("parses a directive with params", () => {
    const content = '# Title\n\n<!-- <cmr cmd="org.list[suffix=app]"> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.parsed.group).toBe("org");
    expect(result[0]!.parsed.subcommand).toBe("list");
    expect(result[0]!.parsed.params).toEqual({ suffix: "app" });
  });

  it("parses a directive with multiple params", () => {
    const content =
      '# Title\n\n<!-- <cmr cmd="org.list[suffix=app,pattern=cli]"> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.parsed.params).toEqual({ suffix: "app", pattern: "cli" });
  });

  it("parses [json] shorthand as output=json", () => {
    const content = '# Title\n\n<!-- <cmr cmd="submodule.list[json]"> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.parsed.group).toBe("submodule");
    expect(result[0]!.parsed.subcommand).toBe("list");
    expect(result[0]!.parsed.params).toEqual({ output: "json" });
  });

  it("finds multiple cmr directives with correct line numbers", () => {
    const content =
      '# Title\n\n<!-- <cmr cmd="project.list"> --><!-- </cmr> -->\n\nSome text\n\n<!-- <cmr cmd="org.stats"> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(2);
    expect(result[0]!.command).toBe("project.list");
    expect(result[0]!.line).toBe(3);
    expect(result[1]!.command).toBe("org.stats");
    expect(result[1]!.line).toBe(7);
  });

  it("returns empty array when no cmr directives exist", () => {
    const content = "# Title\n\nJust plain markdown content.\n";
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(0);
  });

  it("returns only cmr directives when mixed with other directive types", () => {
    const content =
      '# Title\n\n<!-- <fragment src="./README.md"> --><!-- </fragment> -->\n\n<!-- <cmr cmd="org.stats"> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.type).toBe("cmr");
    expect(result[0]!.command).toBe("org.stats");
  });

  it("parses applied cmr directive", () => {
    const content = '# Title\n\n<!-- <cmr cmd="project.list" applied> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.command).toBe("project.list");
    expect(result[0]!.applied).toBe(true);
    expect(result[0]!.rawOpen).toBe('<!-- <cmr cmd="project.list" applied> -->');
  });

  it("marks non-applied directive as not applied", () => {
    const content = '<!-- <cmr cmd="org.stats"> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.applied).toBe(false);
  });

  it("findPendingCmrDirectives excludes applied", () => {
    const content =
      '<!-- <cmr cmd="project.list" applied> --><!-- </cmr> -->\n\n<!-- <cmr cmd="org.stats"> --><!-- </cmr> -->\n';
    const result = findPendingCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.command).toBe("org.stats");
  });

  it("buildPendingCmrDirective produces correct tag", () => {
    expect(buildPendingCmrDirective("project.list")).toBe(
      '<!-- <cmr cmd="project.list"> --><!-- </cmr> -->'
    );
    expect(buildPendingCmrDirective("org.list[suffix=app]")).toBe(
      '<!-- <cmr cmd="org.list[suffix=app]"> --><!-- </cmr> -->'
    );
  });

  it("parses applied directive with params", () => {
    const content = '<!-- <cmr cmd="org.list[suffix=app]" applied> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.command).toBe("org.list[suffix=app]");
    expect(result[0]!.applied).toBe(true);
    expect(result[0]!.parsed.params).toEqual({ suffix: "app" });
  });

  it("skips cmr directive with empty cmd", () => {
    const content = '<!-- <cmr cmd=""> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);
    expect(result).toHaveLength(0);
  });

  it("skips cmr directive with missing cmd", () => {
    const content = "<!-- <cmr> --><!-- </cmr> -->\n";
    const result = findCmrDirectives(content);
    expect(result).toHaveLength(0);
  });

  it("skips cmr directive with malformed cmd (no subcommand)", () => {
    const content = '<!-- <cmr cmd="orphaned"> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);
    expect(result).toHaveLength(0);
  });

  it("skips cmr directive with only dots", () => {
    const content = '<!-- <cmr cmd="."> --><!-- </cmr> -->\n';
    const result = findCmrDirectives(content);
    expect(result).toHaveLength(0);
  });
});
