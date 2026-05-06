/**
 * Issue Template Document Loader
 *
 * Loads issue templates from .github/ISSUE_TEMPLATE/*.yml
 */
import { type IssueTemplateDocument } from "@chimera-lab/core";
/**
 * Load an issue template from file path
 */
export declare function loadIssueTemplate(filePath: string): IssueTemplateDocument;
/**
 * Issue template pattern
 */
export declare const ISSUE_TEMPLATE_PATTERN = ".github/ISSUE_TEMPLATE/*.yml";
//# sourceMappingURL=issue-template.d.ts.map