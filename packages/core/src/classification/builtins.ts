/**
 * Built-in classification schemes validated against ClassificationSchemeSchema.
 *
 * Included built-in IDs:
 * - `chimera-lab`: canonical pivot scheme (7 top-level themes, optional 7.1-7.5
 *   knowledge subtopics, facets as views, support node code `0`).
 * - `lcc`: Library of Congress Classification top-level skeleton (requireCode: true).
 * - `cdd`: Dewey Decimal / CDD top-level skeleton (requireCode: true).
 * - `cdu`: Universal Decimal / CDU top-level skeleton (requireCode: true).
 */

import {
  type BuiltinSchemeId,
  type ClassificationScheme,
  ClassificationSchemeSchema,
} from "./schema.js";

/**
 * Canonical `chimera-lab` scheme.
 *
 * Notes:
 * - Codes are optional (`requireCode: false`).
 * - Seven top-level themes (no `digital-infrastructure`).
 * - Optional `knowledge` subtopics `7.1`-`7.5`.
 * - Support node uses code `0` and is non-failing (`isSupport: true`).
 * - Facets are metadata views, never folders.
 */
export const CHIMERA_LAB_SCHEME: ClassificationScheme = ClassificationSchemeSchema.parse({
  id: "chimera-lab",
  label: "Chimera Lab Canonical Classification",
  description: "Canonical pivot classification scheme for chimera-lab organizations.",
  requireCode: false,
  codePattern: "^(?:0|[1-7](?:\\.[1-5])?)$",
  facets: [
    {
      id: "domain",
      label: "Domain",
      description: "Cross-cutting subject area view (never a folder).",
    },
    {
      id: "audience",
      label: "Audience",
      description: "Intended reader profile view (never a folder).",
    },
    {
      id: "maturity",
      label: "Maturity",
      description: "Lifecycle maturity view (never a folder).",
    },
    {
      id: "format",
      label: "Format",
      description: "Artifact or media format view (never a folder).",
    },
  ],
  nodes: [
    {
      id: "support",
      code: "0",
      slug: "support",
      label: "Support",
      description: "Organization support node (non-failing during validation).",
      isSupport: true,
    },
    {
      id: "philosophy-ethics",
      code: "1",
      slug: "philosophy-ethics",
      label: "Philosophy and Ethics",
    },
    {
      id: "society-governance",
      code: "2",
      slug: "society-governance",
      label: "Society and Governance",
    },
    {
      id: "economy-work",
      code: "3",
      slug: "economy-work",
      label: "Economy and Work",
    },
    {
      id: "science-mathematics",
      code: "4",
      slug: "science-mathematics",
      label: "Science and Mathematics",
    },
    {
      id: "technology-engineering",
      code: "5",
      slug: "technology-engineering",
      label: "Technology and Engineering",
    },
    {
      id: "culture-arts",
      code: "6",
      slug: "culture-arts",
      label: "Culture and Arts",
    },
    {
      id: "knowledge",
      code: "7",
      slug: "knowledge",
      label: "Knowledge",
    },
    {
      id: "knowledge-foundations",
      code: "7.1",
      slug: "knowledge-foundations",
      label: "Knowledge Foundations",
      parent: "knowledge",
      optional: true,
    },
    {
      id: "knowledge-methods",
      code: "7.2",
      slug: "knowledge-methods",
      label: "Knowledge Methods",
      parent: "knowledge",
      optional: true,
    },
    {
      id: "knowledge-curation",
      code: "7.3",
      slug: "knowledge-curation",
      label: "Knowledge Curation",
      parent: "knowledge",
      optional: true,
    },
    {
      id: "knowledge-communication",
      code: "7.4",
      slug: "knowledge-communication",
      label: "Knowledge Communication",
      parent: "knowledge",
      optional: true,
    },
    {
      id: "knowledge-education",
      code: "7.5",
      slug: "knowledge-education",
      label: "Knowledge Education",
      parent: "knowledge",
      optional: true,
    },
  ],
});

/**
 * Library of Congress Classification (LCC) top-level skeleton.
 */
export const LCC_SCHEME: ClassificationScheme = ClassificationSchemeSchema.parse({
  id: "lcc",
  label: "Library of Congress Classification",
  description: "Top-level LCC skeleton mapping into the canonical chimera-lab scheme.",
  requireCode: true,
  codePattern: "^[A-Z]{1,3}(?:\\d+(?:\\.\\d+)?)?$",
  nodes: [
    { id: "A", code: "A", slug: "general-works", label: "General Works", canonicalRef: "support" },
    {
      id: "B",
      code: "B",
      slug: "philosophy-psychology-religion",
      label: "Philosophy, Psychology, and Religion",
      canonicalRef: "philosophy-ethics",
    },
    {
      id: "C",
      code: "C",
      slug: "auxiliary-sciences-of-history",
      label: "Auxiliary Sciences of History",
      canonicalRef: "knowledge",
    },
    {
      id: "D",
      code: "D",
      slug: "world-history",
      label: "World History",
      canonicalRef: "society-governance",
    },
    {
      id: "E",
      code: "E",
      slug: "history-of-the-americas",
      label: "History of the Americas",
      canonicalRef: "society-governance",
    },
    {
      id: "F",
      code: "F",
      slug: "local-history-of-the-americas",
      label: "Local History of the Americas",
      canonicalRef: "society-governance",
    },
    {
      id: "G",
      code: "G",
      slug: "geography-anthropology-recreation",
      label: "Geography, Anthropology, and Recreation",
      canonicalRef: "science-mathematics",
    },
    {
      id: "H",
      code: "H",
      slug: "social-sciences",
      label: "Social Sciences",
      canonicalRef: "economy-work",
    },
    {
      id: "J",
      code: "J",
      slug: "political-science",
      label: "Political Science",
      canonicalRef: "society-governance",
    },
    { id: "K", code: "K", slug: "law", label: "Law", canonicalRef: "society-governance" },
    {
      id: "L",
      code: "L",
      slug: "education",
      label: "Education",
      canonicalRef: "knowledge-education",
    },
    { id: "M", code: "M", slug: "music", label: "Music", canonicalRef: "culture-arts" },
    { id: "N", code: "N", slug: "fine-arts", label: "Fine Arts", canonicalRef: "culture-arts" },
    {
      id: "P",
      code: "P",
      slug: "language-and-literature",
      label: "Language and Literature",
      canonicalRef: "culture-arts",
    },
    {
      id: "Q",
      code: "Q",
      slug: "science",
      label: "Science",
      canonicalRef: "science-mathematics",
    },
    {
      id: "R",
      code: "R",
      slug: "medicine",
      label: "Medicine",
      canonicalRef: "science-mathematics",
    },
    {
      id: "S",
      code: "S",
      slug: "agriculture",
      label: "Agriculture",
      canonicalRef: "technology-engineering",
    },
    {
      id: "T",
      code: "T",
      slug: "technology",
      label: "Technology",
      canonicalRef: "technology-engineering",
    },
    {
      id: "U",
      code: "U",
      slug: "military-science",
      label: "Military Science",
      canonicalRef: "society-governance",
    },
    {
      id: "V",
      code: "V",
      slug: "naval-science",
      label: "Naval Science",
      canonicalRef: "technology-engineering",
    },
    {
      id: "Z",
      code: "Z",
      slug: "bibliography-library-science",
      label: "Bibliography and Library Science",
      canonicalRef: "knowledge-curation",
    },
  ],
});

/**
 * Dewey Decimal Classification (CDD) top-level skeleton.
 */
export const CDD_SCHEME: ClassificationScheme = ClassificationSchemeSchema.parse({
  id: "cdd",
  label: "Dewey Decimal Classification (CDD)",
  description: "Top-level CDD skeleton mapping into the canonical chimera-lab scheme.",
  requireCode: true,
  codePattern: "^\\d{3}(?:\\.\\d+)?$",
  nodes: [
    {
      id: "000",
      code: "000",
      slug: "computer-science-information-general",
      label: "Computer Science, Information, and General Works",
      canonicalRef: "knowledge",
    },
    {
      id: "100",
      code: "100",
      slug: "philosophy-psychology",
      label: "Philosophy and Psychology",
      canonicalRef: "philosophy-ethics",
    },
    {
      id: "200",
      code: "200",
      slug: "religion",
      label: "Religion",
      canonicalRef: "philosophy-ethics",
    },
    {
      id: "300",
      code: "300",
      slug: "social-sciences",
      label: "Social Sciences",
      canonicalRef: "society-governance",
    },
    {
      id: "400",
      code: "400",
      slug: "language",
      label: "Language",
      canonicalRef: "knowledge-communication",
    },
    {
      id: "500",
      code: "500",
      slug: "science",
      label: "Science",
      canonicalRef: "science-mathematics",
    },
    {
      id: "600",
      code: "600",
      slug: "technology",
      label: "Technology",
      canonicalRef: "technology-engineering",
    },
    {
      id: "700",
      code: "700",
      slug: "arts-recreation",
      label: "Arts and Recreation",
      canonicalRef: "culture-arts",
    },
    {
      id: "800",
      code: "800",
      slug: "literature",
      label: "Literature",
      canonicalRef: "culture-arts",
    },
    {
      id: "900",
      code: "900",
      slug: "history-geography",
      label: "History and Geography",
      canonicalRef: "society-governance",
    },
  ],
});

/**
 * Universal Decimal Classification (CDU/UDC) top-level skeleton.
 */
export const CDU_SCHEME: ClassificationScheme = ClassificationSchemeSchema.parse({
  id: "cdu",
  label: "Universal Decimal Classification (CDU)",
  description: "Top-level CDU skeleton mapping into the canonical chimera-lab scheme.",
  requireCode: true,
  codePattern: "^\\d+(?:\\.\\d+)*$",
  nodes: [
    {
      id: "0",
      code: "0",
      slug: "science-knowledge-organization",
      label: "Science and Knowledge Organization",
      canonicalRef: "knowledge",
    },
    {
      id: "1",
      code: "1",
      slug: "philosophy-psychology",
      label: "Philosophy and Psychology",
      canonicalRef: "philosophy-ethics",
    },
    {
      id: "2",
      code: "2",
      slug: "religion-theology",
      label: "Religion and Theology",
      canonicalRef: "philosophy-ethics",
    },
    {
      id: "3",
      code: "3",
      slug: "social-sciences",
      label: "Social Sciences",
      canonicalRef: "society-governance",
    },
    {
      id: "5",
      code: "5",
      slug: "mathematics-natural-sciences",
      label: "Mathematics and Natural Sciences",
      canonicalRef: "science-mathematics",
    },
    {
      id: "6",
      code: "6",
      slug: "applied-sciences-technology",
      label: "Applied Sciences and Technology",
      canonicalRef: "technology-engineering",
    },
    {
      id: "7",
      code: "7",
      slug: "arts-entertainment-sport",
      label: "Arts, Entertainment, and Sport",
      canonicalRef: "culture-arts",
    },
    {
      id: "8",
      code: "8",
      slug: "language-literature",
      label: "Language and Literature",
      canonicalRef: "culture-arts",
    },
    {
      id: "9",
      code: "9",
      slug: "geography-biography-history",
      label: "Geography, Biography, and History",
      canonicalRef: "society-governance",
    },
  ],
});

/**
 * Registry of built-in schemes keyed by exact scheme ID (no scheme ID aliases).
 */
export const BUILTIN_CLASSIFICATION_SCHEMES: Readonly<
  Record<BuiltinSchemeId, ClassificationScheme>
> = {
  "chimera-lab": CHIMERA_LAB_SCHEME,
  cdd: CDD_SCHEME,
  lcc: LCC_SCHEME,
  cdu: CDU_SCHEME,
};

/**
 * Check whether an exact scheme ID refers to a built-in scheme.
 */
export function isBuiltinSchemeId(schemeId: string): schemeId is BuiltinSchemeId {
  return Object.prototype.hasOwnProperty.call(BUILTIN_CLASSIFICATION_SCHEMES, schemeId);
}

/**
 * Retrieve a built-in scheme by exact ID (never aliased).
 */
export function getBuiltinScheme(schemeId: string): ClassificationScheme | undefined {
  if (!isBuiltinSchemeId(schemeId)) return undefined;
  return BUILTIN_CLASSIFICATION_SCHEMES[schemeId];
}
