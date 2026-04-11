/**
 * Typed Headers Registry
 *
 * Registry of 28 canonical H2 headers + 3 variable patterns.
 * Used for validation and enforcement of consistent header naming.
 */

import { z } from "zod";

/**
 * Typed header definition
 */
export const TypedHeaderSchema = z.object({
  /** Header name (without emoji) */
  name: z.string(),
  /** Required emoji shortcode */
  emoji: z.string(),
  /** Description of header purpose */
  description: z.string().optional(),
  /** Whether this is a variable header (allows suffix) */
  variable: z.boolean().optional(),
});

export type TypedHeader = z.infer<typeof TypedHeaderSchema>;

/**
 * Fixed typed headers (28 total)
 */
export const TYPED_HEADERS: Record<string, TypedHeader> = {
  // Meta headers
  Overview: {
    name: "Overview",
    emoji: ":telescope:",
    description: "High-level summary of document",
  },
  "Table of Contents": {
    name: "Table of Contents",
    emoji: ":book:",
    description: "Navigation index",
  },

  // Requirements & specs
  Requirements: {
    name: "Requirements",
    emoji: ":clipboard:",
    description: "Prerequisites and dependencies",
  },
  Specifications: {
    name: "Specifications",
    emoji: ":page_facing_up:",
    description: "Technical specifications",
  },

  // Implementation
  Implementation: {
    name: "Implementation",
    emoji: ":hammer_and_wrench:",
    description: "Implementation details",
  },
  Architecture: {
    name: "Architecture",
    emoji: ":building_construction:",
    description: "System architecture",
  },
  Configuration: {
    name: "Configuration",
    emoji: ":gear:",
    description: "Configuration options",
  },

  // Operations
  Installation: {
    name: "Installation",
    emoji: ":inbox_tray:",
    description: "Installation instructions",
  },
  Usage: {
    name: "Usage",
    emoji: ":rocket:",
    description: "Usage examples",
  },
  Commands: {
    name: "Commands",
    emoji: ":keyboard:",
    description: "CLI commands reference",
  },

  // Documentation
  Guides: {
    name: "Guides",
    emoji: ":world_map:",
    description: "How-to guides",
  },
  Examples: {
    name: "Examples",
    emoji: ":bulb:",
    description: "Code examples",
  },
  References: {
    name: "References",
    emoji: ":books:",
    description: "External references",
  },
  FAQ: {
    name: "FAQ",
    emoji: ":question:",
    description: "Frequently asked questions",
  },

  // Development
  Development: {
    name: "Development",
    emoji: ":hammer_and_wrench:",
    description: "Development workflow",
  },
  Testing: {
    name: "Testing",
    emoji: ":test_tube:",
    description: "Testing instructions",
  },
  Debugging: {
    name: "Debugging",
    emoji: ":bug:",
    description: "Debugging tips",
  },

  // Project management
  Roadmap: {
    name: "Roadmap",
    emoji: ":compass:",
    description: "Future plans",
  },
  Changelog: {
    name: "Changelog",
    emoji: ":memo:",
    description: "Version history",
  },
  Contributing: {
    name: "Contributing",
    emoji: ":handshake:",
    description: "Contribution guidelines",
  },

  // Support
  Support: {
    name: "Support",
    emoji: ":sos:",
    description: "Support resources",
  },
  Troubleshooting: {
    name: "Troubleshooting",
    emoji: ":wrench:",
    description: "Problem solving",
  },

  // Misc
  Security: {
    name: "Security",
    emoji: ":shield:",
    description: "Security information",
  },
  License: {
    name: "License",
    emoji: ":balance_scale:",
    description: "License information",
  },
  Credits: {
    name: "Credits",
    emoji: ":clap:",
    description: "Acknowledgments",
  },
  Glossary: {
    name: "Glossary",
    emoji: ":abc:",
    description: "Term definitions",
  },
  Tools: {
    name: "Tools",
    emoji: ":toolbox:",
    description: "Tools and utilities",
  },
  Resources: {
    name: "Resources",
    emoji: ":link:",
    description: "Additional resources",
  },
};

/**
 * Variable header patterns (3 total)
 * These headers allow a suffix after the colon.
 */
export const VARIABLE_HEADERS: Record<string, TypedHeader> = {
  Step: {
    name: "Step",
    emoji: ":footprints:",
    description: "Step in a sequence (e.g., 'Step: Configure Environment')",
    variable: true,
  },
  Chapter: {
    name: "Chapter",
    emoji: ":closed_book:",
    description: "Document chapter (e.g., 'Chapter: Introduction')",
    variable: true,
  },
  Guide: {
    name: "Guide",
    emoji: ":world_map:",
    description: "Specific guide (e.g., 'Guide: Getting Started')",
    variable: true,
  },
};

/**
 * All typed headers combined
 */
export const ALL_TYPED_HEADERS: Record<string, TypedHeader> = {
  ...TYPED_HEADERS,
  ...VARIABLE_HEADERS,
};

/**
 * Check if a header name is a typed header
 */
export function isTypedHeader(name: string): boolean {
  return name in TYPED_HEADERS;
}

/**
 * Get typed header definition
 */
export function getTypedHeader(name: string): TypedHeader | undefined {
  return TYPED_HEADERS[name];
}

/**
 * Match a variable header pattern
 * @returns The base header if matches, undefined otherwise
 */
export function matchVariableHeader(headerText: string): TypedHeader | undefined {
  for (const [prefix, header] of Object.entries(VARIABLE_HEADERS)) {
    if (headerText.startsWith(`${prefix}:`)) {
      return header;
    }
  }
  return undefined;
}

/**
 * Get expected emoji for a header name
 */
export function getExpectedEmoji(name: string): string | undefined {
  const header = getTypedHeader(name);
  if (header) return header.emoji;

  const variable = matchVariableHeader(name);
  return variable?.emoji;
}

/**
 * Validate header has correct emoji
 */
export function validateHeaderEmoji(
  headerText: string,
  emoji: string | undefined
): { valid: boolean; expected?: string } {
  // Extract the header name (without emoji)
  const trimmed = headerText.trim();

  const expected = getExpectedEmoji(trimmed);
  if (!expected) {
    // Not a typed header, no emoji requirement
    return { valid: true };
  }

  if (!emoji) {
    return { valid: false, expected };
  }

  // Normalize emoji shortcodes
  const normalizedEmoji = emoji.startsWith(":") ? emoji : `:${emoji}:`;
  const normalizedExpected = expected.startsWith(":") ? expected : `:${expected}:`;

  return {
    valid: normalizedEmoji === normalizedExpected,
    expected: normalizedExpected,
  };
}

/**
 * List all typed header names
 */
export function listTypedHeaders(): string[] {
  return Object.keys(TYPED_HEADERS);
}

/**
 * List all variable header prefixes
 */
export function listVariableHeaders(): string[] {
  return Object.keys(VARIABLE_HEADERS);
}
