import { describe, expect, it } from "vitest";
import {
  findTocDirectives,
  findPendingTocDirectives,
  buildAppliedTocDirective,
  replaceAppliedTocBlock,
} from "./template-directives.js";

describe("toc directives", () => {
  it("parses a simple toc directive", () => {
    const content = "# Title\n\n<!-- toc -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].type).toBe("toc");
    expect(result[0].applied).toBe(false);
    expect(result[0].line).toBe(3);
    expect(result[0].raw).toBe("<!-- toc -->");
  });

  it("parses applied toc directive", () => {
    const content = "# Title\n\n<!-- toc;applied -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].applied).toBe(true);
    expect(result[0].raw).toBe("<!-- toc;applied -->");
  });

  it("returns empty for content without toc directives", () => {
    const content = "# Title\n\n<!-- cmr:<project.list> -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(0);
  });

  it("returns only toc directives when mixed with other types", () => {
    const content =
      "<!-- llm<Overview> -->\n\n<!-- toc -->\n\n<!-- cmr:<org.stats> -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].type).toBe("toc");
  });

  it("handles extra whitespace in directive", () => {
    const content = "<!--  toc  -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].applied).toBe(false);
  });

  it("handles extra whitespace in applied directive", () => {
    const content = "<!--  toc;applied  -->\n";
    const result = findTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].applied).toBe(true);
  });
});

describe("findPendingTocDirectives", () => {
  it("excludes applied directives", () => {
    const content =
      "<!-- toc;applied -->\n\nOld content\n\n<!-- toc -->\n";
    const result = findPendingTocDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0].applied).toBe(false);
  });

  it("returns empty when all are applied", () => {
    const content = "<!-- toc;applied -->\n";
    const result = findPendingTocDirectives(content);

    expect(result).toHaveLength(0);
  });
});

describe("buildAppliedTocDirective", () => {
  it("builds applied toc marker", () => {
    expect(buildAppliedTocDirective()).toBe("<!-- toc;applied -->");
  });
});

describe("replaceAppliedTocBlock", () => {
  it("replaces content block between applied toc and next header", () => {
    const content = [
      "## :book: Table of Contents",
      "",
      "<!-- toc;applied -->",
      "",
      "- [Old entry 1](./old1)",
      "- [Old entry 2](./old2)",
      "",
      "## :telescope: Overview",
      "",
      "Content here.",
    ].join("\n");

    const directive = findTocDirectives(content)[0];
    const newContent =
      "<!-- toc;applied -->\n\n- [New entry 1](./new1)\n- [New entry 2](./new2)";

    const result = replaceAppliedTocBlock(content, directive, newContent);

    expect(result).toContain("- [New entry 1](./new1)");
    expect(result).toContain("- [New entry 2](./new2)");
    expect(result).not.toContain("- [Old entry 1](./old1)");
    expect(result).toContain("## :telescope: Overview");
    expect(result).toContain("Content here.");
  });

  it("replaces content block between applied toc and next directive", () => {
    const content = [
      "<!-- toc;applied -->",
      "",
      "- [Old entry](./old)",
      "",
      "<!-- cmr:<org.stats> -->",
    ].join("\n");

    const directive = findTocDirectives(content)[0];
    const newContent = "<!-- toc;applied -->\n\n- [New entry](./new)";

    const result = replaceAppliedTocBlock(content, directive, newContent);

    expect(result).toContain("- [New entry](./new)");
    expect(result).not.toContain("- [Old entry](./old)");
    expect(result).toContain("<!-- cmr:<org.stats> -->");
  });

  it("replaces content block at end of file", () => {
    const content = [
      "# Title",
      "",
      "<!-- toc;applied -->",
      "",
      "- [Old entry](./old1)",
      "- [Old entry](./old2)",
    ].join("\n");

    const directive = findTocDirectives(content)[0];
    const newContent =
      "<!-- toc;applied -->\n\n- [New entry](./new1)\n- [New entry](./new2)";

    const result = replaceAppliedTocBlock(content, directive, newContent);

    expect(result).toContain("- [New entry](./new1)");
    expect(result).not.toContain("- [Old entry](./old1)");
    expect(result).toContain("# Title");
  });

  it("returns original content when directive not found", () => {
    const content = "# Title\n\nSome text\n";
    const directive = {
      type: "toc" as const,
      applied: true,
      line: 5,
      raw: "<!-- toc;applied -->",
    };

    const result = replaceAppliedTocBlock(
      content,
      directive,
      "<!-- toc;applied -->\n\nnew content"
    );
    expect(result).toBe(content);
  });
});
