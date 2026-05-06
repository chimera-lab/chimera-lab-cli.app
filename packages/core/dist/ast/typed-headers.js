/**
 * Typed Headers Registry
 *
 * Registry and helpers for canonical typed markdown headers.
 *
 * Ported from Python main branch semantics:
 * - canonical fixed/variable header registry
 * - case-insensitive lookup
 * - emoji/shortcode-insensitive lookup
 * - alias support for known variants
 */
import { z } from "zod";
import { stripEmoji as stripLeadingEmoji } from "../utils/emoji.js";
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
    /** Semantic category grouping (Structure, Navigation, Discovery, …) */
    category: z.string().optional(),
    /** Concrete usage examples (header titles seen in real docs) */
    examples: z.array(z.string()).optional(),
    /** Whether this is a variable header (allows suffix) */
    variable: z.boolean().optional(),
    /** Optional accepted aliases for lookup */
    aliases: z.array(z.string()).optional(),
});
/**
 * Fixed typed headers.
 *
 * Matches the Python main registry.
 */
export const TYPED_HEADERS = {
    Appendix: {
        name: "Appendix",
        emoji: ":paperclip:",
        description: "Supplementary material",
        category: "Reference",
        examples: ["Appendix A", "Appendix: Glossary"],
    },
    "Common Problems": {
        name: "Common Problems",
        emoji: ":hammer_and_wrench:",
        description: "Known issues and solutions",
        category: "Remediation",
        examples: ["Common Problems", "Troubleshooting"],
    },
    Components: {
        name: "Components",
        emoji: ":jigsaw:",
        description: "System components description",
        category: "Structure",
        examples: ["Components", "Subsystems"],
    },
    Configuration: {
        name: "Configuration",
        emoji: ":wrench:",
        description: "Configuration options and settings",
        category: "Configuration",
        examples: ["Configuration", "Settings"],
    },
    Contributing: {
        name: "Contributing",
        emoji: ":busts_in_silhouette:",
        description: "Contribution guidelines",
        category: "Community",
        examples: ["Contributing"],
    },
    Credits: {
        name: "Credits",
        emoji: ":medal_sports:",
        description: "Contributors and acknowledgments",
        category: "Community",
        examples: ["Credits", "Acknowledgments"],
    },
    Customization: {
        name: "Customization",
        emoji: ":control_knobs:",
        description: "Customization options",
        category: "Configuration",
        examples: ["Customization"],
    },
    Files: {
        name: "Files",
        emoji: ":page_facing_up:",
        description: "File listings and descriptions",
        category: "Structure",
        examples: ["Files", "File Layout"],
    },
    Guides: {
        name: "Guides",
        emoji: ":world_map:",
        description: "Step-by-step guides and tutorials",
        category: "Navigation",
        examples: ["Guides", "Tutorials"],
    },
    Installation: {
        name: "Installation",
        emoji: ":inbox_tray:",
        description: "Installation instructions",
        category: "Input",
        examples: ["Installation", "Setup"],
    },
    Introduction: {
        name: "Introduction",
        emoji: ":loudspeaker:",
        description: "Introductory content",
        category: "Discovery",
        examples: ["Introduction", "Preface"],
    },
    License: {
        name: "License",
        emoji: ":scroll:",
        description: "License information",
        category: "Legal",
        examples: ["License"],
    },
    Material: {
        name: "Material",
        emoji: ":package:",
        description: "Materials and resources",
        category: "Structure",
        examples: ["Material", "Bill of Materials"],
    },
    Notes: {
        name: "Notes",
        emoji: ":notebook:",
        description: "Additional notes and remarks",
        category: "Documentation",
        examples: ["Notes", "Remarks"],
    },
    Overview: {
        name: "Overview",
        emoji: ":telescope:",
        description: "High-level overview",
        category: "Discovery",
        examples: ["Overview", "Summary"],
    },
    References: {
        name: "References",
        emoji: ":books:",
        description: "External references and links",
        category: "Reference",
        examples: ["References"],
    },
    Requirements: {
        name: "Requirements",
        emoji: ":clipboard:",
        description: "Prerequisites and requirements",
        category: "Specification",
        examples: ["Requirements", "Prerequisites"],
    },
    "See Also": {
        name: "See Also",
        emoji: ":link:",
        description: "Related topics and cross-references",
        category: "Reference",
        examples: ["See Also"],
        aliases: ["See also"],
    },
    Skills: {
        name: "Skills",
        emoji: ":dart:",
        description: "Agent skills and capabilities",
        category: "Skills",
        examples: ["Skills", "Capabilities"],
    },
    Software: {
        name: "Software",
        emoji: ":gear:",
        description: "Software dependencies",
        category: "Technology",
        examples: ["Software", "Dependencies"],
    },
    Sources: {
        name: "Sources",
        emoji: ":newspaper:",
        description: "Source materials and citations",
        category: "Reference",
        examples: ["Sources", "Citations"],
    },
    Structure: {
        name: "Structure",
        emoji: ":building_construction:",
        description: "Structural information",
        category: "Architecture",
        examples: ["Structure", "Architecture"],
    },
    Submodule: {
        name: "Submodule",
        emoji: ":card_file_box:",
        description: "Git submodule information",
        category: "Structure",
        examples: ["Submodule", "Submodules"],
        aliases: ["Submodules"],
    },
    "Table Of Contents": {
        name: "Table Of Contents",
        emoji: ":book:",
        description: "Document navigation section",
        category: "Navigation",
        examples: ["Table Of Contents", "TOC"],
        aliases: ["Table of Contents", "TOC"],
    },
    Technologies: {
        name: "Technologies",
        emoji: ":triangular_ruler:",
        description: "Technologies used",
        category: "Technology",
        examples: ["Technologies", "Tech Stack"],
    },
    Terminology: {
        name: "Terminology",
        emoji: ":mag:",
        description: "Terms and definitions",
        category: "Reference",
        examples: ["Terminology", "Glossary"],
    },
    "To-Do List": {
        name: "To-Do List",
        emoji: ":memo:",
        description: "Planned tasks and future work",
        category: "Plan",
        examples: ["To-Do List", "Backlog"],
    },
    Tools: {
        name: "Tools",
        emoji: ":toolbox:",
        description: "Tools and utilities",
        category: "Tools",
        examples: ["Tools", "CLI"],
    },
    Usage: {
        name: "Usage",
        emoji: ":keyboard:",
        description: "Usage instructions and examples",
        category: "Execution",
        examples: ["Usage", "Examples"],
    },
    Warnings: {
        name: "Warnings",
        emoji: ":warning:",
        description: "Important warnings and cautions",
        category: "Alert",
        examples: ["Warnings", "Cautions"],
    },
};
/**
 * Variable header patterns.
 * These headers allow a suffix after the colon.
 */
export const VARIABLE_HEADERS = {
    Step: {
        name: "Step",
        emoji: ":compass:",
        description: "Individual step in guide/chapter",
        category: "Navigation",
        examples: ["Step 1: Install", "Step 2: Configure"],
        variable: true,
    },
    Chapter: {
        name: "Chapter",
        emoji: ":book:",
        description: "Major document section",
        category: "Navigation",
        examples: ["Chapter 1: Introduction", "Chapter 2: Setup"],
        variable: true,
    },
};
/**
 * All typed headers combined
 */
export const ALL_TYPED_HEADERS = {
    ...TYPED_HEADERS,
    ...VARIABLE_HEADERS,
};
function normalizeHeaderName(name) {
    return stripLeadingEmoji(name).replace(/\s+/g, " ").trim().toLowerCase();
}
const FIXED_TYPED_HEADER_INDEX = new Map();
for (const [name, header] of Object.entries(TYPED_HEADERS)) {
    FIXED_TYPED_HEADER_INDEX.set(normalizeHeaderName(name), header);
    for (const alias of header.aliases ?? []) {
        FIXED_TYPED_HEADER_INDEX.set(normalizeHeaderName(alias), header);
    }
}
/**
 * Check if a header name is a typed header
 */
export function isTypedHeader(name) {
    return getTypedHeader(name) !== undefined;
}
/**
 * Get typed header definition
 */
export function getTypedHeader(name) {
    return FIXED_TYPED_HEADER_INDEX.get(normalizeHeaderName(name));
}
/**
 * Match a variable header pattern
 * @returns The base header if matches, undefined otherwise
 */
export function matchVariableHeader(headerText) {
    const normalized = normalizeHeaderName(headerText);
    const colonIndex = normalized.indexOf(":");
    if (colonIndex < 0) {
        return undefined;
    }
    const variablePrefix = normalized.slice(0, colonIndex).trim();
    for (const [prefix, header] of Object.entries(VARIABLE_HEADERS)) {
        if (variablePrefix === prefix.toLowerCase()) {
            return header;
        }
    }
    return undefined;
}
/**
 * Get expected emoji for a header name
 */
export function getExpectedEmoji(name) {
    const header = getTypedHeader(name);
    if (header)
        return header.emoji;
    const variable = matchVariableHeader(name);
    return variable?.emoji;
}
/**
 * Validate header has correct emoji
 */
export function validateHeaderEmoji(headerText, emoji) {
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
export function listTypedHeaders() {
    return Object.keys(TYPED_HEADERS);
}
/**
 * List all variable header prefixes
 */
export function listVariableHeaders() {
    return Object.keys(VARIABLE_HEADERS);
}
//# sourceMappingURL=typed-headers.js.map