import { describe, expect, it } from "vitest";
import {
  findBadgesDirectives,
  findPendingBadgesDirectives,
  parseTemplateDirectives,
} from "./template-directives.js";

describe("badges directive parsing", () => {
  it("parses a pending badges directive", () => {
    const content =
      '<!-- <badges provider="shields.io" name="version"> --><!-- </badges> -->';
    const result = findBadgesDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.type).toBe("badges");
    expect(result[0]!.provider).toBe("shields.io");
    expect(result[0]!.name).toBe("version");
    expect(result[0]!.applied).toBe(false);
    expect(result[0]!.innerContent).toBe("");
  });

  it("parses an applied badges directive", () => {
    const content =
      '<!-- <badges provider="shields.io" name="version" applied> -->![v](https://img.shields.io/badge/version-1.0.0-blue)<!-- </badges> -->';
    const result = findBadgesDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.applied).toBe(true);
    expect(result[0]!.innerContent).toBe(
      "![v](https://img.shields.io/badge/version-1.0.0-blue)"
    );
  });

  it("parses comma-separated names", () => {
    const content =
      '<!-- <badges provider="shields.io" name="version,license,build"> --><!-- </badges> -->';
    const result = findBadgesDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.name).toBe("version,license,build");
  });

  it("defaults provider to 'shields.io' when attr is missing", () => {
    const content = '<!-- <badges name="version"> --><!-- </badges> -->';
    const result = findBadgesDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.provider).toBe("shields.io");
  });

  it("returns null (skips) when name is missing", () => {
    const content = '<!-- <badges provider="shields.io"> --><!-- </badges> -->';
    const result = findBadgesDirectives(content);

    // buildDirective returns null when name is empty; directive is not collected
    expect(result).toHaveLength(0);
  });

  it("returns empty array when no badges directive present", () => {
    const content =
      '# Title\n\n<!-- <cmr cmd="org.list"> --><!-- </cmr> -->\n\nSome text.';
    const result = findBadgesDirectives(content);

    expect(result).toHaveLength(0);
  });

  it("findPendingBadgesDirectives excludes applied directives", () => {
    const content = [
      '<!-- <badges provider="shields.io" name="version"> --><!-- </badges> -->',
      '<!-- <badges provider="shields.io" name="license" applied> -->![license](url)<!-- </badges> -->',
    ].join("\n");

    const all = findBadgesDirectives(content);
    const pending = findPendingBadgesDirectives(content);

    expect(all).toHaveLength(2);
    expect(pending).toHaveLength(1);
    expect(pending[0]!.name).toBe("version");
  });

  it("parseTemplateDirectives includes badges directives in mixed content", () => {
    const content = [
      '<!-- <llm prompt="Overview"> --><!-- </llm> -->',
      '<!-- <badges provider="shields.io" name="version"> --><!-- </badges> -->',
      '<!-- <toc> --><!-- </toc> -->',
    ].join("\n");

    const directives = parseTemplateDirectives(content);
    const badges = directives.filter((d) => d.type === "badges");

    expect(badges).toHaveLength(1);
    expect(badges[0]!.type).toBe("badges");
  });

  it("records correct line number for badges directive", () => {
    const content =
      "# Title\n\nSome text.\n\n" +
      '<!-- <badges provider="shields.io" name="version"> --><!-- </badges> -->';
    const result = findBadgesDirectives(content);

    expect(result).toHaveLength(1);
    expect(result[0]!.line).toBe(5);
  });
});
