import { describe, expect, it } from "vitest";
import {
  findTocDirectives,
  findPendingTocDirectives,
  buildPendingTocDirective,
  replaceDirectiveContent,
} from "./template-directives.js";

describe("toc directives", () => {
  it("parses a simple toc directive", () => {
    const content = "# Title\n\n<!-- <toc> --><!-- </toc> -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.type).toBe("toc");
    expect(result[0]!.applied).toBe(false);
    expect(result[0]!.line).toBe(3);
    expect(result[0]!.rawOpen).toBe("<!-- <toc> -->");
  });

  it("parses applied toc directive", () => {
    const content = "# Title\n\n<!-- <toc applied> --><!-- </toc> -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.applied).toBe(true);
    expect(result[0]!.rawOpen).toBe("<!-- <toc applied> -->");
  });

  it("returns empty for content without toc directives", () => {
    const content = '# Title\n\n<!-- <cmr cmd="project.list"> --><!-- </cmr> -->\n';
    const result = findTocDirectives(content);

    expect(result).toHaveLength(0);
  });

  it("returns only toc directives when mixed with other types", () => {
    const content =
      '<!-- <llm prompt="Overview"> --><!-- </llm> -->\n\n<!-- <toc> --><!-- </toc> -->\n\n<!-- <cmr cmd="org.stats"> --><!-- </cmr> -->\n';
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.type).toBe("toc");
  });

  it("handles extra whitespace in open tag", () => {
    const content = "<!--  <toc>  --><!-- </toc> -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.applied).toBe(false);
  });

  it("handles extra whitespace in applied open tag", () => {
    const content = "<!--  <toc applied>  --><!-- </toc> -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.applied).toBe(true);
  });
});

describe("findPendingTocDirectives", () => {
  it("excludes applied directives", () => {
    const content =
      "<!-- <toc applied> -->\n\nOld content\n\n<!-- </toc> -->\n<!-- <toc> --><!-- </toc> -->\n";
    const result = findPendingTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.applied).toBe(false);
  });

  it("returns empty when all are applied", () => {
    const content = "<!-- <toc applied> --><!-- </toc> -->\n";
    const result = findPendingTocDirectives(content);

    expect(result).toHaveLength(0);
  });
});

describe("buildPendingTocDirective", () => {
  it("builds pending toc marker", () => {
    expect(buildPendingTocDirective()).toBe("<!-- <toc> --><!-- </toc> -->");
  });
});

describe("replaceDirectiveContent (toc)", () => {
  it("replaces content block between toc tags", () => {
    const content = [
      "## :book: Table of Contents",
      "",
      "<!-- <toc applied> -->",
      "",
      "- [Old entry 1](./old1)",
      "- [Old entry 2](./old2)",
      "",
      "<!-- </toc> -->",
      "",
      "## :telescope: Overview",
      "",
      "Content here.",
    ].join("\n");

    const directives = findTocDirectives(content);
    expect(directives).toHaveLength(1);
    const directive = directives[0]!;
    const newBody = "\n\n- [New entry 1](./new1)\n- [New entry 2](./new2)\n\n";
    const result = replaceDirectiveContent(content, directive, newBody);

    expect(result).toContain("- [New entry 1](./new1)");
    expect(result).toContain("- [New entry 2](./new2)");
    expect(result).not.toContain("- [Old entry 1](./old1)");
    expect(result).toContain("## :telescope: Overview");
    expect(result).toContain("Content here.");
  });

  it("replaces content — handles toc followed by another directive", () => {
    const content = [
      "<!-- <toc applied> -->",
      "",
      "- [Old entry](./old)",
      "",
      "<!-- </toc> -->",
      '<!-- <cmr cmd="org.stats"> --><!-- </cmr> -->',
    ].join("\n");

    const directive = findTocDirectives(content)[0]!;
    const newBody = "\n\n- [New entry](./new)\n\n";
    const result = replaceDirectiveContent(content, directive, newBody);

    expect(result).toContain("- [New entry](./new)");
    expect(result).not.toContain("- [Old entry](./old)");
    expect(result).toContain('<!-- <cmr cmd="org.stats"> -->');
  });

  it("replaces content block at end of file", () => {
    const content = [
      "# Title",
      "",
      "<!-- <toc applied> -->",
      "",
      "- [Old entry](./old1)",
      "- [Old entry](./old2)",
      "",
      "<!-- </toc> -->",
    ].join("\n");

    const directive = findTocDirectives(content)[0]!;
    const newBody = "\n\n- [New entry](./new1)\n- [New entry](./new2)\n\n";
    const result = replaceDirectiveContent(content, directive, newBody);

    expect(result).toContain("- [New entry](./new1)");
    expect(result).not.toContain("- [Old entry](./old1)");
    expect(result).toContain("# Title");
  });

  it("returns original content when directive rawOpen not found", () => {
    const content = "# Title\n\nSome text\n";
    const directive = {
      rawOpen: "<!-- <toc applied> -->",
      rawClose: "<!-- </toc> -->",
    };

    const result = replaceDirectiveContent(content, directive, "\n\nnew content\n\n");
    expect(result).toBe(content);
  });
});
