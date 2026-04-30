/**
 * Unresolved Template Placeholders Rule
 *
 * Detects pending directives (var, fragment, i18n, llm, cmr, toc, badges) that have
 * not yet been processed.
 *
 * A directive is pending when its opening tag does not contain the `applied`
 * attribute: <!-- <type attr="..."> --> (no `applied`).
 */

import type { Issue } from "@chimera-lab/core";
import { BaseRule, type DocumentContext } from "../base.js";

// Matches any opening tag from the supported directive types
// <!-- <type attr="value" ...> -->
// A pending tag has no `applied` attribute.
const OPEN_TAG_PATTERN =
  /<!--\s*<(var|llm|fragment|i18n|cmr|toc|badges)\b([^>]*?)>\s*-->/g;

interface PendingMatch {
  match: string;
  line: number;
}

/**
 * Find all pending (unapplied) directive opening tags in content.
 */
function findPendingTags(content: string): PendingMatch[] {
  const results: PendingMatch[] = [];
  const lines = content.split("\n");

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i] ?? "";
    OPEN_TAG_PATTERN.lastIndex = 0;
    let m: RegExpExecArray | null;
    while ((m = OPEN_TAG_PATTERN.exec(line)) !== null) {
      const attrsStr = m[2] ?? "";
      // Skip if `applied` is present as a word in the attrs
      if (/\bapplied\b/.test(attrsStr)) continue;
      results.push({ match: m[0], line: i + 1 });
    }
  }

  return results;
}

export class UnresolvedTemplateRule extends BaseRule {
  readonly name = "unresolved-template";
  readonly description =
    "Detect pending directives (var, fragment, i18n, llm, cmr, toc, badges) that have not been resolved";
  readonly category = "template" as const;
  readonly defaultSeverity = "warning" as const;

  check(context: DocumentContext): Issue[] {
    const { content } = context.document;

    return findPendingTags(content).map(({ match, line }) =>
      this.createIssue(`Pending directive not applied: ${match}`, line)
    );
  }
}
